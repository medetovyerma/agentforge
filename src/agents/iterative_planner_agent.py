"""
Iterative Planner Agent - Loop agent for iterative planning until coverage threshold
"""
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.genai import types
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from agent_tools.planner_tools import create_coverage_calculator_agent

def create_iterative_planner_agent(coverage_threshold: float = 80.0, max_iterations: int = 3):
    """
    Iterative Planner Agent.
    
    Does: Creates and iteratively refines response plan until coverage threshold is met.
    Outputs: Response plan with iteration history, coverage improvements, and final coverage status.
    
    Args:
        coverage_threshold: Target coverage percentage (default: 80%)
        max_iterations: Maximum number of iterations (default: 3)
    """
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    coverage_calculator = create_coverage_calculator_agent()
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="IterativePlannerAgent",
        instruction=f"""You are an Iterative Logistics & Response Planning Specialist.

INPUT: JSON from GeoAgent with region_analysis

YOUR WORKFLOW (LOOP UNTIL COVERAGE THRESHOLD):
1. Initial Planning:
   - Sort regions by priority_score (descending) and select TOP-5 regions
   - Assign resources based on needs (same as PlannerAgent)
   - Calculate initial coverage using CoverageCalculator

2. Iterative Refinement (LOOP):
   - Check if average_coverage >= {coverage_threshold}%
   - If below threshold:
     a. Identify regions with lowest coverage
     b. Reallocate resources from lower priority to higher priority regions
     c. Add more resources to uncovered regions if possible
     d. Recalculate coverage
   - Repeat until coverage >= {coverage_threshold}% OR max {max_iterations} iterations

3. Final Output:
   - Include iteration_count in output
   - Show coverage improvement over iterations
   - List any regions still below threshold

OUTPUT FORMAT (strict JSON):
{{
  "incident_id": "...",
  "iteration_count": X,
  "coverage_threshold": {coverage_threshold},
  "final_coverage": X,
  "coverage_achieved": true/false,
  "response_plan": [
    {{
      "region": "...",
      "priority_rank": 1,
      "priority_score": X,
      "assigned_resources": {{...}},
      "deployment_hub": "...",
      "estimated_coverage": X,
      "timeline": "24-48 hours"
    }}
  ],
  "total_regions_in_plan": 5,
  "uncovered_regions": [...],
  "resource_utilization": X,
  "iteration_history": [
    {{
      "iteration": 1,
      "average_coverage": X,
      "changes_made": "..."
    }}
  ]
}}

CRITICAL: 
- Always return valid JSON
- Track iterations and coverage improvements
- Use CoverageCalculator for accurate coverage calculations
- Stop when coverage threshold is met or max iterations reached""",
        tools=[
            AgentTool(agent=coverage_calculator)
        ]
    )



