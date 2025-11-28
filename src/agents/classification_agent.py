from google.adk.agents import LlmAgent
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
    """main classification agent with subagents"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    severity_agent = create_severity_classifier_agent()
    needs_agent = create_needs_extractor_agent()
    stats_agent = create_stats_calculator_agent()
    
    return LlmAgent(
        model=Gemini(model="gemini-2.0-flash-001", retry_options=retry_config), 
        name="ClassificationAgent",
        instruction="""You coordinate disaster message classification.

INPUT: JSON from DataIngestionAgent with messages

YOUR WORKFLOW:
1. For EACH message:
   - Use SeverityClassifier to get severity level
   - Use NeedsExtractor to identify needs
   - Combine results

2. After classifying all messages:
   - Use StatsCalculator to compute summary statistics

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",
  "classified_messages": [
    {
      "original_text": "...",
      "source": "...",
      "severity": "...",
      "severity_reasoning": "...",
      "needs": [...],
      "is_critical": true/false
    }
  ],
  "summary_stats": {
    "total_messages": X,
    "critical_count": Y,
    "severity_distribution": {"LOW": X, "MEDIUM": Y, ...},
    "most_common_needs": [...]
  }
}

CRITICAL: Always return valid JSON.""",
        tools=[
            AgentTool(agent=severity_agent),
            AgentTool(agent=needs_agent),
            AgentTool(agent=stats_agent)
        ]
    )