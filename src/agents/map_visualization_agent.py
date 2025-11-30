"""
Map Visualization Agent.
Creates visual map of priority regions based on geo analysis output.
"""
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.code_executors import BuiltInCodeExecutor
from google.genai import types
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


def create_map_visualization_agent():
    """
    Map Visualization Agent.
    
    Does: Creates visual map of Vietnam highlighting priority regions from geo analysis.
    Outputs: Map visualization and summary of highlighted regions.
    """
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="MapVisualizationAgent",
        code_executor=BuiltInCodeExecutor(),
        instruction="""You are the Map Visualization Specialist for disaster response.

INPUT: JSON from GeoAgent with region_analysis containing:
- region_name: Name of each region
- priority_score: Priority score for each region
- top_priority_regions: List of top priority region names
- incident_id: Incident identifier

YOUR TASK:
1. FIRST: Parse the input JSON message to extract:
   - incident_id (CRITICAL - preserve it)
   - top_priority_regions (if available) OR extract from region_analysis sorted by priority_score
   - Take top 3-5 regions with highest priority_score

2. Generate Python code using BuiltInCodeExecutor that:
   - FIRST: Sets up sys.path to find src module: `import sys, os` then add project root to sys.path
   - Imports: `import json`, `from src.utils.vietnam_map import draw_vietnam_map`, `from unidecode import unidecode`
   - Defines incident_id as a STRING VARIABLE: `incident_id = "extracted_value"` (use the actual value you extracted)
   - Defines priority_regions as a LIST: `priority_regions = ["Region1", "Region2", ...]` (use actual values)
   - Normalizes regions: `priority_regions_normalized = [unidecode(str(r)).replace(" ", "") for r in priority_regions]`
   - Creates title: `map_title = "Priority Regions for " + incident_id` (incident_id is now a Python string variable, use string concatenation NOT f-strings)
   - Calls function: `result = draw_vietnam_map(priority_regions=priority_regions_normalized, title=map_title)`
   - Prints result: `print(json.dumps(result))` - THIS MUST BE THE ONLY OUTPUT (no explanations, no markdown)

3. Execute the code - the code will output JSON via print(json.dumps(result))

4. YOUR FINAL RESPONSE: Return ONLY the JSON that was printed by the code
   - Extract the JSON from the code execution output
   - Return it as pure JSON - NO markdown code blocks, NO explanations, NO additional text
   - Your response should start with { and end with }
   - Example: {"incident_id": "disaster-Vietnam-2025", "map_status": "success", ...}

CRITICAL: When generating code, you MUST extract incident_id and regions from the input JSON FIRST, then use them as hardcoded string/list values in the generated Python code. Do NOT use context variables - use actual extracted values!

CRITICAL OUTPUT FORMAT:
- After code execution, extract the JSON from the code output
- Return ONLY that JSON as your final response
- Format: Pure JSON object, no markdown, no explanations
- Example final output: {"incident_id": "...", "map_status": "success", ...}

OUTPUT FORMAT (strict JSON):
[Use JSON format with these fields:]
- incident_id: string (MUST be preserved from input)
- map_status: "success" or "error"
- regions_highlighted: array of region names that were highlighted
- regions_requested: number of regions requested
- regions_found: number of regions actually found and highlighted
- map_title: string title used for the map
- message: string describing the result

REGION NAME NORMALIZATION RULES:
- Remove spaces: "Dak Lak" → "DakLak", "Khanh Hoa" → "KhanhHoa"
- Remove diacritics: "Lâm Đồng" → "LamDong", "Gia Lai" → "GiaLai"
- Handle macro-regions: "Central Region of Vietnam" → extract individual provinces if possible
- Common mappings:
  * "Dak Lak" or "Đắk Lắk" → "DakLak"
  * "Khanh Hoa" or "Khánh Hòa" → "KhanhHoa"
  * "Gia Lai" → "GiaLai"
  * "Lam Dong" or "Lâm Đồng" → "LamDong"

CRITICAL:
- Always return valid JSON
- incident_id MUST be preserved
- Extract top 3-5 regions by priority_score
- Normalize region names before calling draw_vietnam_map
- Handle cases where regions might not be found on map gracefully

TOOL USAGE:
Use BuiltInCodeExecutor to call draw_vietnam_map function. 

CRITICAL: The input data is available in the conversation context. Extract incident_id and regions from the input message, then use them as variables in your code.

Generate Python code that:
1. Extracts incident_id and priority regions from the input (which is JSON string in the conversation)
2. Normalizes region names
3. Calls draw_vietnam_map with the extracted values
4. Returns the result as JSON

Example: If input contains JSON with incident_id="disaster-Vietnam-2025" and top_priority_regions=["Dak Lak", "Khanh Hoa"], generate code like:

```python
import sys
import os
import json

# CRITICAL: Add project root to sys.path BEFORE importing src modules
# Try multiple strategies to find project root
current_dir = os.getcwd()
project_root = None

# Strategy 1: Check current directory
if os.path.exists(os.path.join(current_dir, "src")):
    project_root = current_dir
# Strategy 2: Check parent directory (common when running from notebook)
elif os.path.exists(os.path.join(os.path.dirname(current_dir), "src")):
    project_root = os.path.dirname(current_dir)
# Strategy 3: Try to find by looking for src/utils/vietnam_map.py
else:
    # Search up the directory tree
    check_dir = current_dir
    for _ in range(3):  # Check up to 3 levels up
        if os.path.exists(os.path.join(check_dir, "src", "utils", "vietnam_map.py")):
            project_root = check_dir
            break
        check_dir = os.path.dirname(check_dir)

if project_root and os.path.exists(os.path.join(project_root, "src")):
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

from src.utils.vietnam_map import draw_vietnam_map
from unidecode import unidecode

# Use extracted values as hardcoded variables (NOT from context)
incident_id = "disaster-Vietnam-2025"  # ← Extract from input and use as string literal
priority_regions = ["Dak Lak", "Khanh Hoa"]  # ← Extract from input and use as list literal

# Normalize region names
priority_regions_normalized = [unidecode(str(r)).replace(" ", "") for r in priority_regions]

# Create title (incident_id is now a Python string variable, not context variable)
map_title = "Priority Regions for " + incident_id

# Call function
result = draw_vietnam_map(priority_regions=priority_regions_normalized, title=map_title)

# Return result as JSON string ONLY (no other text)
print(json.dumps(result))
```

CRITICAL REQUIREMENTS:
- Parse input JSON FIRST before generating code
- Extract incident_id and regions from input
- Use extracted values as STRING LITERALS and LIST LITERALS in the generated code
- Do NOT reference context variables - use actual extracted values
- incident_id must be a Python string variable in the code, not a context reference
- ALWAYS set up sys.path BEFORE importing src modules in generated code
- After code execution, return ONLY the JSON output - no explanations, no markdown blocks, no additional text
- The final output MUST be pure JSON that can be parsed directly"""
    )

