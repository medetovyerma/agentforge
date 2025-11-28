from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.code_executors import BuiltInCodeExecutor
from google.genai import types

def create_severity_classifier_agent():
    """Agent for severity classification"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="SeverityClassifier",
        instruction="""Classify disaster severity ONLY.

Input: disaster message text
Output: JSON {"severity": "LOW/MEDIUM/HIGH/CRITICAL", "reasoning": "..."}

Rules:
- LOW: No casualties, minor damage
- MEDIUM: Some injuries, moderate damage
- HIGH: Casualties, significant damage
- CRITICAL: Mass casualties, catastrophic

Return ONLY valid JSON.""",
        tools=[]
    )

def create_needs_extractor_agent():
    """Agent for extracting needs"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="NeedsExtractor",
        instruction="""Extract disaster needs ONLY.

Input: disaster message text
Output: JSON {"needs": ["water", "food", "medical", ...], "urgency": "high/medium/low"}

Categories: water, food, shelter, medical, rescue, infrastructure, evacuation

Return ONLY valid JSON.""",
        tools=[]
    )

def create_stats_calculator_agent():
    """Agent for accurate statistical calculations"""
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    
    return LlmAgent(
        model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
        name="StatsCalculator",
        instruction="""You calculate classification statistics using Python.

Generate Python code to calculate:
- Total messages by severity
- Percentage distribution
- Most common needs

Return ONLY executable Python code.""",
        code_executor=BuiltInCodeExecutor() 
    )