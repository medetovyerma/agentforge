from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.code_executors import BuiltInCodeExecutor
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.genai import types
from mcp import StdioServerParameters
import os


def create_region_aggregator_agent():
    """Agent for aggregating disaster data by regions"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="RegionAggregator",
        instruction="""Aggregate disaster data by region.

Input: classified messages with locations
Output: JSON with regional summaries + estimated coordinates

For each unique region/location:
- Count total messages
- Count by severity (CRITICAL, HIGH, MEDIUM, LOW)
- Aggregate all unique needs
- Calculate affected_population estimate
- IMPORTANT: Estimate latitude/longitude for the region (use your knowledge of geography)

Example: "Hanoi" → [21.02, 105.84], "Dak Lak" → [12.67, 108.04]

Return ONLY valid JSON:
{
  "regions": [
    {
      "region_name": "...",
      "estimated_coords": [latitude, longitude],
      "total_messages": X,
      "severity_counts": {"CRITICAL": X, "HIGH": Y, ...},
      "all_needs": ["water", "medical", ...],
      "estimated_affected": X
    }
  ]
}""",
        tools=[]
    )


def create_priority_calculator_agent():
    """Agent for calculating priority_score using Python"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="PriorityCalculator",
        instruction="""Calculate priority scores using Python code.

Formula:
priority_score = (CRITICAL_count * 100) + (HIGH_count * 50) + (MEDIUM_count * 20) + (LOW_count * 5)

Generate Python code that:
1. Takes region data with severity_counts
2. Calculates priority_score for each region
3. Sorts regions by priority_score (descending)
4. Returns sorted list

Return ONLY executable Python code.""",
        code_executor=BuiltInCodeExecutor()
    )


def create_infrastructure_locator_agent():
    """Agent for finding infrastructure via MCP SerpAPI"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    # Configure MCP server
    serpapi_mcp_params = StdioServerParameters(
        command="python",
        args=[os.path.abspath("mcp_servers/serpapi_maps.py")],
        request_timeout=20
    )
    
    serpapi_toolset = McpToolset(connection_params=serpapi_mcp_params)
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="InfrastructureLocator",
        instruction="""Find critical infrastructure near affected regions using search_google_maps tool.

For EACH region with coordinates [lat, lon]:
1. Based on needs, decide what to search:
   - "medical" need → search_google_maps("hospitals", lat, lon, 13)
   - "evacuation" need → search_google_maps("airports", lat, lon, 12)
   - "power" need → search_google_maps("power stations", lat, lon, 13)
   - "shelter" need → search_google_maps("emergency shelters", lat, lon, 13)

2. Extract from results:
   - name, type, address
   - coordinates, status, rating
   - phone, website

Return JSON with infrastructure for each region.""",
        tools=[serpapi_toolset]
    )