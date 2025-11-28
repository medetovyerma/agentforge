from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.genai import types
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from agent_tools.geo_tools import (
    create_region_aggregator_agent,
    create_priority_calculator_agent,
    create_infrastructure_locator_agent
)

def create_geo_agent():
    """Geo & Impact Agent с MCP SerpAPI"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    aggregator = create_region_aggregator_agent()
    calculator = create_priority_calculator_agent()
    locator = create_infrastructure_locator_agent()
    
    return LlmAgent(
        model=Gemini(model="gemini-2.0-flash-001", retry_options=retry_config),
        name="GeoAgent",
        instruction="""You are the Geo & Impact Analysis Specialist with MCP-powered infrastructure search.

INPUT: JSON from ClassificationAgent with classified messages

YOUR WORKFLOW:
1. Use RegionAggregator to group messages by region + get coordinates
2. Use PriorityCalculator to compute priority_score for each region
3. Use InfrastructureLocator (with MCP SerpAPI) to find REAL nearby infrastructure

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",
  "region_analysis": [
    {
      "region_name": "...",
      "coordinates": [lat, lon],
      "priority_score": X,
      "severity_breakdown": {"CRITICAL": X, "HIGH": Y, ...},
      "needs": ["water", "medical", ...],
      "estimated_affected": X,
      "nearby_infrastructure": [
        {
          "name": "...",
          "type": "hospital/airport/...",
          "address": "...",
          "coordinates": [lat, lon],
          "status": "open/closed",
          "rating": X,
          "phone": "...",
          "website": "..."
        }
      ]
    }
  ],
  "top_priority_regions": ["region1", "region2", ...],
  "total_regions_affected": X
}

CRITICAL: Always return valid JSON. Sort regions by priority_score (highest first).""",
        tools=[
            AgentTool(agent=aggregator),
            AgentTool(agent=calculator),
            AgentTool(agent=locator)
        ]
    )