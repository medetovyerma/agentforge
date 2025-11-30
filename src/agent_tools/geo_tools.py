from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.code_executors import BuiltInCodeExecutor
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.genai import types
from mcp import StdioServerParameters
import os
import logging

logger = logging.getLogger(__name__)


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

CRITICAL: Return MAXIMUM 5 regions:
- Prioritize regions with most CRITICAL messages
- Prioritize regions with highest total message count
- If more than 5 regions found, select top 5 by severity and message count
- This optimization reduces processing time and API calls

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
}

Maximum 5 regions in the output array.""",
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
    
    # Get absolute path to MCP server script
    # Handle multiple cases: running from project root, from src/, or from notebook
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_dir))
    
    # Try multiple path options
    possible_paths = [
        os.path.join(project_root, "mcp_servers", "serpapi_maps.py"),
        os.path.abspath("mcp_servers/serpapi_maps.py"),
        os.path.join(os.getcwd(), "mcp_servers", "serpapi_maps.py"),
    ]
    
    mcp_script_path = None
    for path in possible_paths:
        if os.path.exists(path):
            mcp_script_path = os.path.abspath(path)
            break
    
    if not mcp_script_path:
        # Fallback: use relative path and hope it works
        mcp_script_path = os.path.join(project_root, "mcp_servers", "serpapi_maps.py")
        import warnings
        warnings.warn(f"MCP script not found at expected locations. Using: {mcp_script_path}")
    
    # Log the path being used for debugging
    logger.info(f"Using MCP script path: {mcp_script_path}")
    logger.info(f"MCP script exists: {os.path.exists(mcp_script_path)}")
    
    # Configure MCP server with increased timeout to account for retry logic
    # With optimized retry (3 retries, 10s timeout, shorter delays): 
    # max time per request ≈ (10s * 4 attempts) + (0.5 + 1 + 2) delays ≈ 45 seconds
    # For multiple regions (2 searches per region) + potential slow API responses:
    # Setting to 180 seconds to provide sufficient buffer
    serpapi_mcp_params = StdioServerParameters(
        command="python",
        args=[mcp_script_path],
        request_timeout=180  # Increased to 180 seconds to account for retry logic, multiple requests, and slow API responses
    )
    
    serpapi_toolset = McpToolset(connection_params=serpapi_mcp_params)
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="InfrastructureLocator",
        instruction="""Find critical infrastructure near affected regions using search_google_maps tool.

CRITICAL PERFORMANCE OPTIMIZATION: Process ONLY TOP-3 regions to avoid MCP timeouts.

STEP 1: Identify TOP-3 regions by priority:
- If input contains priority_score, sort regions by priority_score (descending) and take top 3
- If input contains severity_counts, prioritize regions with most CRITICAL messages
- If no priority info, take first 3 regions from the list
- Process ONLY these top 3 regions - skip all others

STEP 2: For EACH of the TOP-3 regions with coordinates [lat, lon]:
1. **MANDATORY SEARCH** (perform for ALL top-3 regions):
   - search_google_maps("airports", lat, lon, 12) - CRITICAL for deployment
   
2. **OPTIONAL SEARCH** (only if medical need is critical):
   - search_google_maps("hospitals", lat, lon, 13) - Only if region has "medical" in needs list
   
3. **SKIP ALL OTHER SEARCHES**:
   - Do NOT search for power stations, shelters, or ports
   - Do NOT process regions beyond top 3

STEP 3: Extract from results:
   - name, type (airport/hospital)
   - address, coordinates [lat, lon]
   - status (open/closed/unknown), rating
   - phone, website (if available)

STEP 4: Format results:
   - Group by region
   - Include found infrastructure (airports, and hospitals if searched)
   - If search returns no results, include empty array [] for that type
   - For regions NOT in top-3, include them with empty infrastructure array []

Return JSON with infrastructure for each region. Format:
{
  "regions": [
    {
      "region_name": "...",
      "infrastructure": [
        {"name": "...", "type": "airport", ...},
        {"name": "...", "type": "hospital", ...}  // Only if searched
      ]
    }
  ]
}

CRITICAL REQUIREMENTS: 
- Process ONLY top 3 regions (by priority_score or CRITICAL count)
- Always search for airports for top-3 regions (minimum 1 search per top-3 region)
- Only search for hospitals if region has "medical" need
- For regions beyond top-3, include them with empty infrastructure array []
- Maximum 3-6 API calls total (3 airports + up to 3 hospitals) to avoid MCP timeouts""",
        tools=[serpapi_toolset]
    )