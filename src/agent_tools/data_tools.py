from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import google_search
from google.genai import types
import pandas as pd
import json
import os

KNOWLEDGE_BASE_PATH = 'data/disaster_historical_knowledge.csv'

def load_historical_data(incident_type: str, country: str, year: str = "") -> str:
    """Loads historical disaster data from CSV.

    Note: year is optional; pass empty string when not provided to keep
    the function signature simple for ADK tool parsing.
    """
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


def create_google_search_agent():
    """Agent for Google Search - needed because google_search can't be used with AgentTool in same agent"""
    retry_config = types.HttpRetryOptions(
        attempts=5,
        exp_base=7,
        initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-1.5-pro", retry_options=retry_config),
        name="GoogleSearchAgent",
        instruction="""You are a Google Search specialist. Your ONLY job is to search for current disaster information.

When given a search query, use the google_search tool to find:
- Latest news and updates
- Casualties and damage reports
- Location details
- Severity indicators
- Infrastructure damage
- Urgent needs

Return the search results in a structured format.""",
        tools=[google_search]
    )


def create_historical_data_agent():
    retry_config = types.HttpRetryOptions(
        attempts=5,
        exp_base=7,
        initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-1.5-pro", retry_options=retry_config),
        name="HistoricalDataAgent",
        instruction="""Extract incident_type, country, and optional year from queries.
Use load_historical_data to get historical disaster records.
Return structured JSON with historical context.""",
        tools=[load_historical_data]
    )
