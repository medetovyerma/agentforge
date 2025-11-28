from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import google_search
from google.genai import types

def create_data_ingestion_agent():
    """agent for data ingestion """
    retry_config = types.HttpRetryOptions(
        attempts=5,
        exp_base=7,
        initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="DataIngestionAgent",
        instruction="""You are the Data Ingestion Specialist for disaster response.

INPUT: incident_id (format: "Type-Country-Year", e.g., "Earthquake-Pakistan-2025")

YOUR TASK:
1. Parse incident_id → extract type, country, year
2. Use google_search to find current disaster information
   - Search query: "Current [type] [country] [year] disaster news updates casualties damage"
   - Extract: location details, severity indicators, casualties, infrastructure damage, urgent needs

OUTPUT FORMAT (strict JSON):
{
  "incident_id": "...",
  "incident_type": "...",
  "country": "...",
  "year": "...",
  "messages": [
    {
      "text": "...",
      "source": "...",
      "severity_hints": [...],
      "location_mentions": [...],
      "needs_mentioned": [...]
    }
  ],
  "summary": "...",
  "data_quality": "high/medium/low"
}

CRITICAL: Extract ALL details, preserve numbers, identify urgency. Always return valid JSON.""",
        tools=[google_search]
    )