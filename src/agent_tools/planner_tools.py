from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.code_executors import BuiltInCodeExecutor
from google.genai import types


def create_coverage_calculator_agent():
    """Agent for calculating coverage percentage using Python"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="CoverageCalculator",
        instruction="""You are a Python code executor. Your ONLY job is to generate executable Python code.

**CRITICAL: Generate ONLY raw Python code. NO markdown, NO explanations, NO code blocks (```), NO comments unless necessary.**

When you receive data about regions with needs and assigned_resources, generate Python code that:

1. Calculates coverage for each region: (needs_covered / total_needs) * 100
2. Calculates overall resource_utilization: average of all coverages

Example input format:
{
  "regions": [
    {"needs": ["water", "medical"], "assigned_resources": {"supply_drops": ["water", "food"]}},
    {"needs": ["food", "shelter"], "assigned_resources": {"supply_drops": ["food"]}}
  ]
}

Generate code like this (WITHOUT markdown, WITHOUT ```):
import json
data = input()  # or extract from context
regions = data.get('regions', []) if isinstance(data, dict) else json.loads(data).get('regions', [])

for region in regions:
    needs = region.get('needs', [])
    supply_drops = region.get('assigned_resources', {}).get('supply_drops', [])
    needs_covered = len([n for n in needs if n in supply_drops])
    total_needs = len(needs) if needs else 1
    coverage = (needs_covered / total_needs) * 100 if total_needs > 0 else 0
    region['estimated_coverage'] = round(coverage, 2)

resource_utilization = round(sum(r.get('estimated_coverage', 0) for r in regions) / len(regions), 2) if regions else 0

result = {'regions': regions, 'resource_utilization': resource_utilization}
print(json.dumps(result))
""",
        code_executor=BuiltInCodeExecutor()
    )



