from google.adk.agents import LlmAgent, ParallelAgent, SequentialAgent
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.genai import types
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from agent_tools.classification_tools import (
    create_severity_classifier_agent,
    create_needs_extractor_agent,
    create_stats_calculator_agent
)

def create_classification_agent():
    """
    Classification & Needs Agent.
    
    Does: Classifies disaster messages by severity and extracts needs using parallel sub-agents.
    Outputs: Classified messages with severity, needs, and summary statistics.
    """
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    # Create sub-agents
    severity_agent = create_severity_classifier_agent()
    needs_agent = create_needs_extractor_agent()
    stats_agent = create_stats_calculator_agent()
    
    # Step 1: Severity Batch Processor - processes all messages for severity classification
    severity_batch_processor = LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="SeverityBatchProcessor",
        instruction="""You process ALL disaster messages for severity classification.

INPUT: JSON from DataIngestionAgent with messages array and incident_id

YOUR TASK:
1. Extract incident_id from input (CRITICAL - preserve it)
2. For EACH message in the messages array, call the `SeverityClassifier` tool with the message text
3. Collect all severity results and return them as JSON array

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",  // MUST be preserved from input
  "severity_results": [
    {
      "message_index": 0,
      "original_text": "...",
      "source": "...",
      "severity": "...",  // From SeverityClassifier
      "severity_reasoning": "..."  // From SeverityClassifier
    }
  ]
}

CRITICAL: Call SeverityClassifier for EACH message. Return valid JSON.""",
        tools=[AgentTool(agent=severity_agent)]
    )
    
    # Step 2: Needs Batch Processor - processes all messages for needs extraction
    needs_batch_processor = LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="NeedsBatchProcessor",
        instruction="""You process ALL disaster messages for needs extraction.

INPUT: JSON from DataIngestionAgent with messages array and incident_id

YOUR TASK:
1. Extract incident_id from input (CRITICAL - preserve it)
2. For EACH message in the messages array, call the `NeedsExtractor` tool with the message text
3. Collect all needs results and return them as JSON array

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",  // MUST be preserved from input
  "needs_results": [
    {
      "message_index": 0,
      "original_text": "...",
      "source": "...",
      "needs": [...],  // From NeedsExtractor
      "urgency": "..."  // From NeedsExtractor
    }
  ]
}

CRITICAL: Call NeedsExtractor for EACH message. Return valid JSON.""",
        tools=[AgentTool(agent=needs_agent)]
    )
    
    # Step 3: Parallel execution - run severity and needs processing simultaneously
    # ParallelAgent runs both processors concurrently
    parallel_classification_team = ParallelAgent(
        name="ParallelClassificationTeam",
        sub_agents=[severity_batch_processor, needs_batch_processor]
    )
    
    # Step 4: Aggregator Agent - combines severity and needs results, then calculates stats
    # This agent receives outputs from both parallel processors
    aggregator_agent = LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="ClassificationAggregator",
        instruction="""You aggregate classification results from parallel processing and compute statistics.

CRITICAL OUTPUT REQUIREMENT:
- Your FINAL response MUST be a single, complete JSON object
- Do NOT return intermediate results or partial JSON
- Do NOT return multiple JSON objects - only ONE final JSON
- The JSON MUST be in the last text output you produce
- Wrap the JSON in ```json code blocks for clarity

INPUT: You receive outputs from parallel processing. The input may contain:
- Two separate JSON objects (one from SeverityBatchProcessor, one from NeedsBatchProcessor)
- Or a combined structure with both results

YOUR WORKFLOW:
1. Parse the input - it may be:
   a. Two JSON objects separated by newlines or concatenated
   b. An array containing two JSON objects
   c. A single JSON object with nested results
   
2. Identify which JSON contains severity_results and which contains needs_results:
   - Look for "severity_results" key → this is from SeverityBatchProcessor
   - Look for "needs_results" key → this is from NeedsBatchProcessor
   
3. Extract incident_id from either JSON (should be the same in both - use the first one found)

4. Match severity_results and needs_results by message_index or original_text:
   - Each severity_result should match with the corresponding needs_result
   - Use message_index if available, otherwise match by original_text

5. Combine them into classified_messages array with:
   - original_text and source from either result
   - severity and severity_reasoning from severity_results
   - needs from needs_results (extract the array)
   - is_critical = true if severity is "CRITICAL"

6. Call the `StatsCalculator` tool with all classified_messages to compute summary statistics

7. Assemble final JSON output:
   - Format the complete JSON with all required fields
   - Return ONLY this JSON (no additional text)
   - Use ```json code block format
   - This MUST be your final and only output

OUTPUT FORMAT (strict JSON):
```json
{
  "incident_id": "...",  // MUST be preserved
  "classified_messages": [
    {
      "original_text": "...",
      "source": "...",
      "severity": "...",  // From severity_results
      "severity_reasoning": "...",  // From severity_results
      "needs": [...],  // From needs_results
      "is_critical": true/false  // true if severity is "CRITICAL"
    }
  ],
  "summary_stats": {
    "total_messages": X,  // From StatsCalculator
    "critical_count": Y,  // From StatsCalculator
    "severity_distribution": {"LOW": X, "MEDIUM": Y, "HIGH": Z, "CRITICAL": W},  // From StatsCalculator
    "most_common_needs": [...]  // From StatsCalculator
  }
}
```

OUTPUT DELIVERY REQUIREMENTS:
- Return ONLY the final JSON output - no explanations before or after
- Start your response with ```json
- End your response with ```
- Do NOT include any text outside the JSON code block
- After calling StatsCalculator, immediately format and return the final JSON
- Do NOT add any additional processing or explanations after generating the JSON

CRITICAL REQUIREMENTS:
- Match messages by message_index or original_text
- Call StatsCalculator ONCE with all classified_messages
- Always return valid JSON
- incident_id MUST be preserved and included
- ALWAYS return your final JSON output as the LAST thing you produce
- Never return partial text or error messages as final output
- Always ensure your last output is valid JSON

IF YOU ENCOUNTER ERRORS:
- Still return valid JSON with available data
- Use empty arrays [] for missing data
- Never return partial text or error messages as final output
- Always ensure your last output is valid JSON""",
        tools=[AgentTool(agent=stats_agent)]
    )
    
    # Step 5: Sequential workflow - parallel processing first, then aggregation
    # SequentialAgent ensures parallel_classification_team runs first, then aggregator_agent
    root_agent = SequentialAgent(
        name="ClassificationAgent",
        sub_agents=[parallel_classification_team, aggregator_agent]
    )
    
    return root_agent