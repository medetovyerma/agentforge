from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.genai import types
import pandas as pd
import json
import os

KNOWLEDGE_BASE_PATH = 'data/disaster_historical_knowledge.csv'

def load_historical_data(incident_type: str, country: str, year: str = None) -> str:
    """Loads historical disaster data from CSV."""
    print(f"   -> [HISTORICAL] Loading: {incident_type} in {country}, year: {year}")
    
    if not os.path.exists(KNOWLEDGE_BASE_PATH):
        return json.dumps({"error": "File not found", "data": []})
        
    try:
        df = pd.read_csv(KNOWLEDGE_BASE_PATH)
        
        filtered_df = df[
            (df['incident_type'].str.contains(incident_type, case=False, na=False)) &
            (df['region_name'].str.contains(country, case=False, na=False))
        ]
        
        if year:
            filtered_df = filtered_df[filtered_df['start_time'].str.contains(year, na=False)]
        
        filtered_df = filtered_df.head(5)
        
        return json.dumps({
            "status": "success", 
            "count": len(filtered_df),
            "data": filtered_df.to_dict(orient='records')
        })
    except Exception as e:
        return json.dumps({"error": str(e), "data": []})


def create_historical_data_agent():
    retry_config = types.HttpRetryOptions(
        attempts=5,
        exp_base=7,
        initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="HistoricalDataAgent",
        instruction="""Extract incident_type, country, and optional year from queries.
Use load_historical_data to get historical disaster records.
Return structured JSON with historical context.""",
        tools=[load_historical_data]
    )