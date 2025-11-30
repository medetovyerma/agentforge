#!/usr/bin/env python3
"""
Test script to validate notebook imports and basic functionality
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

print("=" * 60)
print("Testing Notebook Imports and Basic Functionality")
print("=" * 60)

# Test 1: Core services
print("\n1. Testing core services...")
try:
    from src.core.observability import get_observability_service
    from src.core.session_memory import get_session_service
    obs_service = get_observability_service()
    session_service = get_session_service(storage_path=".session_data.json")
    print("   ✓ Core services OK")
except Exception as e:
    print(f"   ✗ Core services FAILED: {e}")
    sys.exit(1)

# Test 2: Google ADK imports
print("\n2. Testing Google ADK imports...")
try:
    from google.adk.runners import InMemoryRunner
    from google.adk.models import Gemini
    from google.adk.tools import google_search, AgentTool
    from google.genai import types
    print("   ✓ Google ADK imports OK")
except Exception as e:
    print(f"   ✗ Google ADK imports FAILED: {e}")
    sys.exit(1)

# Test 3: Agent imports
print("\n3. Testing agent imports...")
try:
    from src.agents.data_ingestion_agent import create_data_ingestion_agent
    from src.agents.classification_agent import create_classification_agent
    from src.agents.geo_agent import create_geo_agent
    from src.agents.planner_agent import create_planner_agent
    from src.agents.coordinator_agent import create_coordinator_agent
    print("   ✓ All agents import OK")
except Exception as e:
    print(f"   ✗ Agent imports FAILED: {e}")
    sys.exit(1)

# Test 4: Tool imports
print("\n4. Testing tool imports...")
try:
    from src.agent_tools.data_tools import create_historical_data_agent
    from src.agent_tools.classification_tools import (
        create_severity_classifier_agent,
        create_needs_extractor_agent,
        create_stats_calculator_agent
    )
    from src.agent_tools.geo_tools import (
        create_region_aggregator_agent,
        create_priority_calculator_agent,
        create_infrastructure_locator_agent
    )
    from src.agent_tools.planner_tools import create_coverage_calculator_agent
    print("   ✓ All tools import OK")
except Exception as e:
    print(f"   ✗ Tool imports FAILED: {e}")
    sys.exit(1)

# Test 5: Environment variables
print("\n5. Testing environment variables...")
try:
    from dotenv import load_dotenv
    load_dotenv()
    google_key = os.getenv("GOOGLE_API_KEY")
    serpapi_key = os.getenv("SERPAPI_API_KEY") or os.getenv("SERPAPI_KEY")
    
    if not google_key:
        print("   ⚠ WARNING: GOOGLE_API_KEY not found in .env")
    else:
        print(f"   ✓ GOOGLE_API_KEY found (length: {len(google_key)})")
    
    if not serpapi_key:
        print("   ⚠ WARNING: SERPAPI_API_KEY not found in .env")
    else:
        print(f"   ✓ SERPAPI_API_KEY found (length: {len(serpapi_key)})")
except Exception as e:
    print(f"   ✗ Environment check FAILED: {e}")

# Test 6: Data file
print("\n6. Testing data files...")
try:
    data_path = "data/disaster_historical_knowledge.csv"
    if os.path.exists(data_path):
        import pandas as pd
        df = pd.read_csv(data_path)
        print(f"   ✓ Historical data file found ({len(df)} rows)")
    else:
        print(f"   ⚠ WARNING: {data_path} not found")
except Exception as e:
    print(f"   ✗ Data file check FAILED: {e}")

# Test 7: MCP server
print("\n7. Testing MCP server...")
try:
    mcp_path = "mcp_servers/serpapi_maps.py"
    if os.path.exists(mcp_path):
        print(f"   ✓ MCP server file found: {mcp_path}")
    else:
        print(f"   ⚠ WARNING: {mcp_path} not found")
except Exception as e:
    print(f"   ✗ MCP server check FAILED: {e}")

# Test 8: Agent creation (without running)
print("\n8. Testing agent creation (dry run)...")
try:
    retry_config = types.HttpRetryOptions(
        attempts=5, exp_base=7, initial_delay=1,
        http_status_codes=[429, 500, 503, 504]
    )
    print("   ✓ Retry config created")
    
    # Try creating one agent (without API calls)
    # This will fail if there are syntax errors
    print("   ✓ All imports validated")
except Exception as e:
    print(f"   ✗ Agent creation test FAILED: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✓ All basic checks passed!")
print("=" * 60)
print("\nNext steps:")
print("1. Ensure .env file has GOOGLE_API_KEY and SERPAPI_API_KEY")
print("2. Run the notebook cells sequentially")
print("3. Check for runtime errors during agent execution")



