from google.adk.agents import LlmAgent, SequentialAgent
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
    """
    Geo & Impact Agent.
    
    Does: Aggregates disaster data by regions, calculates priority scores, and locates infrastructure.
    Outputs: Regional analysis with priority scores, severity breakdown, needs, and nearby infrastructure.
    """
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    # Create sub-agents
    region_aggregator = create_region_aggregator_agent()
    priority_calculator = create_priority_calculator_agent()
    infrastructure_locator = create_infrastructure_locator_agent()
    
    # Step 1: Region Aggregator - groups messages by region and gets coordinates
    # This must run first as other agents depend on its output
    region_aggregator_agent = LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="RegionAggregatorAgent",
        instruction="""You aggregate disaster data by regions and extract coordinates.

INPUT: JSON from ClassificationAgent with classified_messages and incident_id

YOUR TASK:
1. Extract and preserve incident_id from input (CRITICAL - must be included in output)
2. Call the `RegionAggregator` tool to group messages by region + get coordinates
3. Return the aggregated regional data

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",  // MUST be preserved from input
  "regions": [
    {
      "region_name": "...",
      "estimated_coords": [latitude, longitude],
      "total_messages": X,
      "severity_counts": {"CRITICAL": X, "HIGH": Y, "MEDIUM": Z, "LOW": W},
      "all_needs": ["water", "medical", ...],
      "estimated_affected": X
    }
  ]
}

CRITICAL: Call RegionAggregator tool. Return valid JSON.""",
        tools=[AgentTool(agent=region_aggregator)]
    )
    
    # Step 2: Priority Calculator Processor - computes priority scores for regions
    priority_processor = LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="PriorityProcessor",
        instruction="""You calculate priority scores for regions.

INPUT: You receive regional data from RegionAggregator with format:
{
  "incident_id": "...",
  "regions": [
    {
      "region_name": "...",
      "estimated_coords": [lat, lon],
      "severity_counts": {...},
      "all_needs": [...],
      "estimated_affected": X
    }
  ]
}

YOUR TASK:
1. Extract incident_id and regions data
2. Call the `PriorityCalculator` tool with regions data to compute priority_score for each region
3. Return regions with ALL original data PLUS calculated priority_score

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",  // MUST be preserved
  "regions": [
    {
      "region_name": "...",
      "estimated_coords": [lat, lon],  // Preserve from input
      "priority_score": X,  // From PriorityCalculator
      "severity_counts": {...},  // Preserve from input
      "all_needs": [...],  // Preserve from input
      "estimated_affected": X  // Preserve from input
    }
  ]
}

CRITICAL: 
- Call PriorityCalculator tool to compute priority_score
- Preserve ALL original region data (coordinates, severity_counts, needs, estimated_affected)
- Return valid JSON""",
        tools=[AgentTool(agent=priority_calculator)]
    )
    
    # Step 3: Infrastructure Locator Processor - finds infrastructure for regions
    infrastructure_processor = LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="InfrastructureProcessor",
        instruction="""You find critical infrastructure near affected regions.

INPUT: You receive regional data from PriorityProcessor with format:
{
  "incident_id": "...",
  "regions": [
    {
      "region_name": "...",
      "estimated_coords": [lat, lon],
      "priority_score": X,  // ← Use this to identify top-3 regions
      "severity_counts": {...},
      "all_needs": [...],
      "estimated_affected": X
    }
  ]
}

YOUR TASK:
1. Extract incident_id and regions data with coordinates and priority_score
2. **CRITICAL**: Identify TOP-3 regions by priority_score:
   - Sort regions by priority_score (descending - highest first)
   - Select top 3 regions with highest priority_score
   - These are the ONLY regions that will have infrastructure searches
3. Call the `InfrastructureLocator` tool with ALL regions data (it will process only top-3 internally)
   - The InfrastructureLocator will automatically identify and process only top-3 regions by priority_score
   - It will search for airports for top-3 regions
   - It will search for hospitals only if medical need exists in top-3 regions
4. Return regions with infrastructure data (preserve region_name and coordinates for ALL regions)
   - Top-3 regions will have infrastructure data
   - Other regions will have empty infrastructure array []

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",  // MUST be preserved
  "regions": [
    {
      "region_name": "...",  // Preserve from input
      "estimated_coords": [lat, lon],  // Preserve from input
      "nearby_infrastructure": [
        {
          "name": "...",
          "type": "airport/hospital",
          "address": "...",
          "coordinates": [lat, lon],
          "status": "open/closed/unknown",
          "rating": X,
          "phone": "...",
          "website": "..."
        }
      ]
    }
  ]
}

CRITICAL: 
- Call InfrastructureLocator tool with all regions (it will optimize internally)
- InfrastructureLocator processes ONLY top-3 regions to avoid timeouts
- For regions beyond top-3, infrastructure will be empty array []
- Preserve region_name and coordinates from input for ALL regions
- Return valid JSON""",
        tools=[AgentTool(agent=infrastructure_locator)]
    )
    
    # Step 4: Sequential execution - run priority calculation first, then infrastructure search
    # Changed from parallel to sequential to avoid MCP timeout issues
    # PriorityProcessor runs first (fast), then InfrastructureProcessor (slower due to MCP/API calls)
    sequential_analysis_team = SequentialAgent(
        name="SequentialAnalysisTeam",
        sub_agents=[priority_processor, infrastructure_processor]
    )
    
    # Step 5: Aggregator Agent - combines all results into final output
    aggregator_agent = LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="GeoAggregator",
        instruction="""You aggregate geo analysis results from sequential processing and create final output.

INPUT: You receive outputs from sequential processing:
1. First output: regions with priority_score (from PriorityProcessor)
   - Contains: incident_id, regions array with priority_score, severity_counts, needs, estimated_affected, coordinates
2. Second output: regions with nearby_infrastructure (from InfrastructureProcessor)
   - Contains: incident_id, regions array with nearby_infrastructure, region_name, coordinates

The input may be:
- Two JSON objects (from sequential execution)
- An array of two JSON objects
- Two JSON objects separated by newlines
- A single JSON object with nested results

YOUR WORKFLOW:
1. Parse the input - identify both JSON objects
2. Extract incident_id (should be the same in both - use the first one found)
3. Match regions from both inputs by region_name:
   - Priority data: region_name, priority_score, severity_counts, needs, estimated_affected, coordinates
   - Infrastructure data: region_name, nearby_infrastructure, coordinates
   
4. Combine them into region_analysis array with:
   - region_name, coordinates (from priority output)
   - priority_score (from priority output)
   - severity_breakdown (from priority output, rename severity_counts)
   - needs (from priority output, rename all_needs)
   - estimated_affected (from priority output)
   - nearby_infrastructure (from infrastructure output)

5. Sort regions by priority_score (descending - highest first)
6. Extract top_priority_regions (top 3-5 region names by priority_score)
7. Calculate total_regions_affected (count of unique regions)
8. Assemble final JSON output

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",  // MUST be preserved
  "region_analysis": [
    {
      "region_name": "...",
      "coordinates": [lat, lon],  // From RegionAggregator
      "priority_score": X,  // From PriorityProcessor
      "severity_breakdown": {"CRITICAL": X, "HIGH": Y, "MEDIUM": Z, "LOW": W},  // From RegionAggregator
      "needs": ["water", "medical", ...],  // From RegionAggregator
      "estimated_affected": X,  // From RegionAggregator
      "nearby_infrastructure": [...]  // From InfrastructureProcessor
    }
  ],
  "top_priority_regions": ["region1", "region2", ...],  // Top 3-5 by priority_score
  "total_regions_affected": X  // Count of unique regions
}

CRITICAL REQUIREMENTS:
- Match regions by region_name across all inputs
- Sort region_analysis by priority_score (descending)
- Always return valid JSON
- incident_id MUST be preserved and included
- For EACH region, nearby_infrastructure MUST include at least airports (hospitals are optional)
- If infrastructure search failed, include empty array [] but still provide region data
- Note: Infrastructure search is optimized - airports are mandatory, hospitals are optional""",
        tools=[]
    )
    
    # Step 6: Sequential workflow - region aggregation first, then sequential analysis, then aggregation
    # SequentialAgent ensures: RegionAggregator → SequentialAnalysisTeam → GeoAggregator
    root_agent = SequentialAgent(
        name="GeoAgent",
        sub_agents=[region_aggregator_agent, sequential_analysis_team, aggregator_agent]
    )
    
    return root_agent