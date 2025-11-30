from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.genai import types
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from agent_tools.planner_tools import create_coverage_calculator_agent
from models.planner_output import PlannerAgentOutput

def create_planner_agent():
    """
    Logistics & Response Planner Agent.
    
    Does: Creates response plan by allocating resources to top-priority regions based on needs and infrastructure.
    Outputs: Response plan with resource allocation, deployment hubs, timelines, and coverage estimates.
    """
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    coverage_calculator = create_coverage_calculator_agent()
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="PlannerAgent",
        output_schema=PlannerAgentOutput,
        instruction="""You are the Logistics & Response Planning Specialist for disaster response.

INPUT: JSON from GeoAgent with region_analysis (regions with priority_score, needs, infrastructure) and incident_id

YOUR WORKFLOW:
1. **FIRST**: Extract and preserve incident_id from input JSON (CRITICAL - must be included in output)
   - If missing, use "Unknown-[country]-[year]" format based on region names

2. Sort regions by priority_score (descending) and select TOP-5 regions

3. For each top-5 region:
   a. Analyze needs list to determine required resources
   b. Assign resources based on needs:
      - "medical" need → medical_teams (calculate based on estimated_affected: ~1 team per 20k people)
      - "rescue" or "emergency services" need → rescue_teams (calculate based on severity: CRITICAL=more teams)
      - "water", "food", "shelter" needs → supply_drops (list all relevant supply types)
      - Determine transport method based on infrastructure (prefer airports if available)
   
   c. Select best deployment_hub from nearby_infrastructure:
      - **PREFERRED**: Airports with status="open" and high rating (best for rapid deployment)
      - **FALLBACK 1**: Hospitals with status="open" (if no airports)
      - **FALLBACK 2**: Any infrastructure with coordinates (if no airports/hospitals)
      - **FALLBACK 3**: Use region_name + "Central Hub" (if no infrastructure found)
   
   d. Calculate estimated_coverage using CoverageCalculator:
      - **MANDATORY**: Call CoverageCalculator with region data (needs + assigned_resources)
      - Pass data as: {"regions": [{"needs": [...], "assigned_resources": {...}}, ...]}
      - CoverageCalculator will return calculated coverage values
      - Extract estimated_coverage for each region from tool result
   e. Determine timeline based on priority_score and infrastructure availability:
      - priority_score > 0.8: "24-48 hours"
      - priority_score 0.6-0.8: "48-72 hours"
      - priority_score < 0.6: "72-96 hours"

4. Identify uncovered_regions (regions not in top-5)
5. Calculate overall resource_utilization using CoverageCalculator:
   - **MANDATORY**: Call CoverageCalculator with all regions data
   - Extract resource_utilization from tool result

RESOURCE ALLOCATION RULES:
- medical_teams: Base on needs and affected population (1 team per 15-25k people)
- rescue_teams: Base on severity (CRITICAL: 1 team per 10k, HIGH: 1 per 20k, MEDIUM: 1 per 30k)
- supply_drops: Include all needs from ["water", "food", "medical", "shelter", "power"]
- transport: 
  * "Air via [Airport Name]" if airport available with status="open"
  * "Ground transport via [Hospital Name]" if only hospitals available
  * "Ground transport" if no infrastructure found

FALLBACK LOGIC (if data is incomplete):
- If incident_id missing: Extract from region names or use "Unknown-[country]-[year]"
- If infrastructure missing: Use region_name as deployment_hub, use "Ground transport"
- If estimated_affected missing: Estimate based on severity_counts (CRITICAL=high, HIGH=medium, etc.)
- If needs missing: Use ["water", "food", "medical"] as default

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",  // MUST be included
  "response_plan": [
    {
      "region": "...",
      "priority_rank": 1,
      "priority_score": X,
      "assigned_resources": {
        "medical_teams": X,
        "rescue_teams": X,
        "supply_drops": ["water", "food", "medical"],
        "transport": "Air via [Airport Name]" or "Ground transport"
      },
      "deployment_hub": "...",  // Airport name, hospital name, or region_name + " Central Hub"
      "estimated_coverage": X,
      "timeline": "24-48 hours"
    }
  ],
  "total_regions_in_plan": 5,
  "uncovered_regions": ["region_name1", "region_name2"],
  "resource_utilization": X
}

CRITICAL: 
- Always return valid JSON
- incident_id MUST be included (extract from input or generate)
- Sort response_plan by priority_rank (1, 2, 3, 4, 5)
- Ensure all top-5 regions have complete resource assignments
- Use fallback logic if data is incomplete - NEVER ask for more information
- Use CoverageCalculator for coverage and utilization calculations""",
        tools=[
            AgentTool(agent=coverage_calculator)
        ]
    )


