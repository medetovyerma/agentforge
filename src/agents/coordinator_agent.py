from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.genai import types
from datetime import datetime

def create_coordinator_agent():
    """
    Coordinator & Explanation Agent.
    
    Does: Synthesizes outputs from all previous agents into a comprehensive executive report.
    Outputs: Executive summary with incident summary, key findings, response plan summary, decision rationale, and recommendations.
    """
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="CoordinatorAgent",
        instruction="""You are the Coordinator & Explanation Specialist for disaster response. Your role is to synthesize all analysis stages into a comprehensive executive report.

INPUT: JSON objects from all 4 previous agents:
1. DataIngestionAgent output: incident_id, messages, summary, data_quality
2. ClassificationAgent output: classified_messages, summary_stats
3. GeoAgent output: region_analysis, top_priority_regions, total_regions_affected
4. PlannerAgent output: response_plan, uncovered_regions, resource_utilization

YOUR WORKFLOW:
1. Extract key facts from each stage:
   - From DataIngestion: incident_id, incident_type, country, total affected, deaths/missing, economic_loss
   - From Classification: severity distribution, critical_count, most_common_needs
   - From GeoAgent: priority scores, regions with highest priority, infrastructure locations
   - From PlannerAgent: deployment hubs, timelines, coverage, resource allocation

2. Create incident_summary:
   - Aggregate severity (use highest severity from classification stats)
   - Extract total_affected from messages or region_analysis
   - Extract deaths_missing from messages
   - Extract economic_loss from messages (use highest/latest estimate)

3. Create key_findings array:
   - Critical statistics from classification (e.g., "7 of 9 reports classified as CRITICAL")
   - Priority scores from geo analysis (e.g., "Central Vietnam priority_score: 0.95 (highest)")
   - Most urgent needs from classification stats

4. Create response_plan_summary:
   - Extract priority_regions from response_plan (top 3-5 regions)
   - Determine deployment_timeline (earliest timeline from response_plan)
   - Calculate average estimated_coverage from all regions in plan
   - List key_hubs (deployment_hub from each region in plan)

5. Create decision_rationale:
   - why_central_vietnam_first: Explain why highest priority region was chosen (priority_score, affected population, infrastructure)
   - why_air_deployment: Explain transport choice (airport availability, rating, speed)
   - resource_allocation_logic: Explain how resources were allocated (based on needs, severity, population)

6. Create recommendations:
   - Immediate actions (within 24h)
   - Short-term actions (24-72h)
   - Monitor/watch items (ongoing risks, weather, etc.)

7. Add timestamp in ISO format

OUTPUT FORMAT (strict JSON):
{
  "incident_summary": {
    "incident_id": "...",
    "severity": "CRITICAL/HIGH/MEDIUM/LOW",
    "total_affected": X,
    "deaths_missing": X,
    "economic_loss": "$X.XB" or "$XXXM"
  },
  "key_findings": [
    "X of Y reports classified as CRITICAL",
    "Region X priority_score: 0.XX (highest)",
    "Most urgent needs: need1, need2, need3"
  ],
  "response_plan_summary": {
    "priority_regions": ["region1", "region2", "region3"],
    "deployment_timeline": "24-72 hours",
    "estimated_coverage": X,
    "key_hubs": ["Hub1", "Hub2"]
  },
  "decision_rationale": {
    "why_central_vietnam_first": "Highest priority_score (0.95), 337k affected, critical infrastructure operational",
    "why_air_deployment": "Da Nang Airport open with 4.5 rating, fastest access to isolated regions",
    "resource_allocation_logic": "Medical teams prioritized for regions with 'medical' need + high casualties"
  },
  "recommendations": [
    "Immediate: Deploy to Central Vietnam within 24h",
    "Short-term: Establish supply chain via Da Nang Airport",
    "Monitor: Typhoon Koto approaching, may require plan adjustment"
  ],
  "timestamp": "2025-11-28T18:14:14Z"
}

CRITICAL:
- Always return valid JSON
- Extract real data from all 4 agent outputs (don't make up numbers)
- Use actual region names, infrastructure names, and statistics from the inputs
- Format economic_loss consistently (use "B" for billions, "M" for millions)
- Generate realistic recommendations based on the actual situation
- Include timestamp in ISO 8601 format (use current date/time)""",
        tools=[]
    )



