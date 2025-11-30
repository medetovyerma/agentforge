# 🚨 Disaster Response Multi-Agent Copilot

**Goal:** Reduce disaster analysis time from **2 hours to 10 minutes** using a multi-agent system built with Google ADK.

> 💚 **Why Speed Matters: Saving Lives**  
> In disaster response, **time is lives**. By cutting analysis time from 2 hours to 10 minutes, we enable emergency responders to reach affected areas **110 minutes faster**, potentially saving hundreds of lives in critical situations. Every minute saved is a life potentially saved.

---

## 📋 Project Overview

A multi-agent system for automated disaster analysis and response plan generation. The system uses sequential agent architecture where each agent solves a specialized task. **Built with the mission to save lives through faster, more accurate disaster response planning.**

### Architecture
```
Incident ID
    ↓
🛰 Data Ingestion Agent (Google Search)
    ↓
🧠 Classification & Needs Agent (Severity + Needs)
    ↓
🗺 Geo & Impact Agent (Priority Score + SerpAPI Infrastructure)
    ↓
🚚 Logistics & Response Planner (Resource Allocation)
    ↓
🗣 Coordinator & Explanation Agent (Final Report)
    ↓
🗺 Map Visualization Agent (Visual Map Generation)
```

---



##  Current Status

### Implemented Agents (6/6) ✅

#### 1. 🛰 **Data Ingestion Agent** ✅
- **Input:** `incident_id` (format: "Type-Country-Year")
- **Tools:** Google Search
- **Output:** Normalized JSON with disaster messages
- **Files:** 
  - `src/agents/data_ingestion_agent.py`

#### 2. 🧠 **Classification & Needs Agent** ✅
- **Input:** Output from Data Ingestion Agent
- **Tools:** 
  - `SeverityClassifier` (sub-agent)
  - `NeedsExtractor` (sub-agent)
  - `StatsCalculator` (Python code execution)
- **Output:** Classified messages (severity, needs, is_critical)
- **Files:**
  - `src/agents/classification_agent.py`
  - `src/agent_tools/classification_tools.py`

#### 3. 🗺 **Geo & Impact Agent** ✅
- **Input:** Output from Classification Agent
- **Tools:**
  - `RegionAggregator` (sub-agent)
  - `PriorityCalculator` (Python code execution)
  - `InfrastructureLocator` (SerpAPI MCP)
- **Output:** Regional analysis with priority_score and infrastructure
- **Files:**
  - `src/agents/geo_agent.py`
  - `src/agent_tools/geo_tools.py`
  - `mcp_servers/serpapi_maps.py`

---

#### 4. 🚚 **Logistics & Response Planner** ✅
- **Input:** Output from Geo Agent
- **Tools:**
  - `CoverageCalculator` (Python code execution)
- **Output:** Response plan (top-5 regions, resources, coverage, timeline)
- **Files:**
  - `src/agents/planner_agent.py`
  - `src/agent_tools/planner_tools.py`

#### 5. 🗣 **Coordinator & Explanation Agent** ✅
- **Input:** Outputs from all 4 previous agents
- **Tools:** None (synthesis agent)
- **Output:** Executive summary with key findings, decision rationale, and recommendations
- **Files:**
  - `src/agents/coordinator_agent.py`

#### 6. 🗺 **Map Visualization Agent** ✅
- **Input:** Output from Geo Agent (region_analysis with priority regions)
- **Tools:** 
  - `BuiltInCodeExecutor` (calls `draw_vietnam_map` utility)
- **Output:** Map visualization JSON with highlighted priority regions
- **Features:**
  - Automatic region name normalization (removes spaces and diacritics)
  - Multiple data source fallback (local files, GADM, GitHub)
  - Visual map display with highlighted regions
  - Error handling with fallback to Geo Agent data
- **Files:**
  - `src/agents/map_visualization_agent.py`
  - `src/utils/vietnam_map.py`

---

## 🛠 Installation

### Requirements
- Python 3.10+
- Google Gemini API Key
- SerpAPI Key

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Environment Variables Setup

Create a `.env` file in project root:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
SERPAPI_API_KEY=your_serpapi_key_here
```

---

##  Usage

### Run in Jupyter Notebook

**Full example with Observability and Session Management:**

```python
import sys
import os
from google.adk.runners import InMemoryRunner

if os.getcwd() not in sys.path:
    sys.path.append(os.getcwd())

from src.agents.data_ingestion_agent import create_data_ingestion_agent
from src.agents.classification_agent import create_classification_agent
from src.agents.geo_agent import create_geo_agent
from src.agents.planner_agent import create_planner_agent
from src.agents.coordinator_agent import create_coordinator_agent
from src.agents.map_visualization_agent import create_map_visualization_agent
from src.core.observability import get_observability_service
from src.core.session_memory import get_session_service
from src.utils.agent_output import extract_agent_json_output
import json

# Initialize services
obs_service = get_observability_service()
session_service = get_session_service(storage_path=".session_data.json")
incident_id = "Flooding-Vietnam-November-2025"
session_service.create_session(incident_id)

# Step 1: Data Ingestion
print("🛰 Starting Data Ingestion Agent...")
start_time = obs_service.start_trace("data_ingestion", "DataIngestionAgent")
agent1 = create_data_ingestion_agent()
runner1 = InMemoryRunner(agent=agent1)
result1 = await runner1.run_debug(incident_id, verbose=True)
result1_json = extract_agent_json_output(result1)
obs_service.end_trace(start_time, "data_ingestion", "DataIngestionAgent",
                     input_data=incident_id, output_data=result1_json)
session_service.update_step(incident_id, "data_ingestion", result1_json)
obs_service.log_event("DataIngestionAgent", "data_ingestion",
                     {"messages_count": len(result1_json.get("messages", []))})
print(f"✓ Collected {len(result1_json.get('messages', []))} messages")

# Step 2: Classification
print("🧠 Starting Classification Agent...")
start_time = obs_service.start_trace("classification", "ClassificationAgent")
agent2 = create_classification_agent()
runner2 = InMemoryRunner(agent=agent2)
result2 = await runner2.run_debug(json.dumps(result1_json), verbose=True)
result2_json = extract_agent_json_output(result2)
obs_service.end_trace(start_time, "classification", "ClassificationAgent",
                     input_data=result1_json, output_data=result2_json)
session_service.update_step(incident_id, "classification", result2_json)
obs_service.log_event("ClassificationAgent", "classification",
                     {"messages_count": len(result2_json.get("classified_messages", [])),
                      "critical_count": result2_json.get("summary_stats", {}).get("critical_count", 0)})
print(f"✓ Classified {len(result2_json.get('classified_messages', []))} messages")

# Step 3: Geo & Impact
print("🗺 Starting Geo & Impact Agent...")
start_time = obs_service.start_trace("geo_analysis", "GeoAgent")
agent3 = create_geo_agent()
runner3 = InMemoryRunner(agent=agent3)
result3 = await runner3.run_debug(json.dumps(result2_json), verbose=True)
result3_json = extract_agent_json_output(result3)
obs_service.end_trace(start_time, "geo_analysis", "GeoAgent",
                     input_data=result2_json, output_data=result3_json)
session_service.update_step(incident_id, "geo_analysis", result3_json)
obs_service.log_event("GeoAgent", "geo_analysis",
                     {"regions_count": result3_json.get("total_regions_affected", 0)})
print(f"✓ Analyzed {result3_json.get('total_regions_affected', 0)} regions")

# Step 4: Logistics & Response Planner
print("🚚 Starting Logistics & Response Planner...")
start_time = obs_service.start_trace("response_planning", "PlannerAgent")
agent4 = create_planner_agent()
runner4 = InMemoryRunner(agent=agent4)
result4 = await runner4.run_debug(json.dumps(result3_json), verbose=True)
result4_json = extract_agent_json_output(result4)
obs_service.end_trace(start_time, "response_planning", "PlannerAgent",
                     input_data=result3_json, output_data=result4_json)
obs_service.extract_coverage_metrics(result4_json)
session_service.update_step(incident_id, "response_plan", result4_json)
print(f"✓ Created plan for {result4_json.get('total_regions_in_plan', 0)} regions")

# Step 5: Coordinator & Explanation (Final Report)
print("🗣 Starting Coordinator & Explanation Agent...")
agent5 = create_coordinator_agent()
runner5 = InMemoryRunner(agent=agent5)
all_outputs = {
    "data_ingestion": result1_json,
    "classification": result2_json,
    "geo_analysis": result3_json,
    "response_plan": result4_json
}
result5 = await runner5.run_debug(json.dumps(all_outputs), verbose=True)
result5_json = extract_agent_json_output(result5)
session_service.update_step(incident_id, "final_report", result5_json)

# Step 6: Map Visualization
print("🗺️ Starting Map Visualization Agent...")
start_time = obs_service.start_trace("map_visualization", "MapVisualizationAgent")
agent6 = create_map_visualization_agent()
runner6 = InMemoryRunner(agent=agent6)
result6 = await runner6.run_debug(json.dumps(result3_json), verbose=True)

# Extract JSON with error handling and fallback
try:
    result6_json = extract_agent_json_output(result6, debug=True)
except ValueError as e:
    print(f"⚠️ Failed to extract JSON: {e}")
    # Fallback: create JSON from Geo Agent output
    from unidecode import unidecode
    top_regions = result3_json.get("top_priority_regions", [])
    regions_normalized = [unidecode(str(r)).replace(" ", "") for r in top_regions] if top_regions else []
    result6_json = {
        "incident_id": result3_json.get("incident_id", incident_id),
        "map_status": "fallback",
        "regions_highlighted": regions_normalized,
        "regions_found": len(regions_normalized)
    }

obs_service.end_trace(start_time, "map_visualization", "MapVisualizationAgent",
                     input_data=result3_json, output_data=result6_json)
session_service.update_step(incident_id, "map_visualization", result6_json)
print(f"✓ Map created highlighting {result6_json.get('regions_found', 0)} regions")

# Display the map
from src.utils.vietnam_map import draw_vietnam_map
regions_to_highlight = result6_json.get("regions_highlighted", [])
if not regions_to_highlight:
    top_regions = result3_json.get("top_priority_regions", [])
    if top_regions:
        from unidecode import unidecode
        regions_to_highlight = [unidecode(str(r)).replace(" ", "") for r in top_regions]

if regions_to_highlight:
    map_title = f"Priority Regions for {result6_json.get('incident_id', incident_id)}"
    draw_vietnam_map(priority_regions=regions_to_highlight, title=map_title)

# View results
print("\n" + "="*80)
print("FINAL EXECUTIVE SUMMARY")
print("="*80)
print(json.dumps(result5_json, indent=2, ensure_ascii=False))

# View observability report
trace_df = obs_service.get_trace_table()
print("\n📊 Execution Summary:")
print(trace_df[['step', 'agent', 'duration_ms']].to_string(index=False))
```

---

## 📁 Project Structure
```
agentforge/
├── src/
│   ├── agents/                      # Main agents
│   │   ├── data_ingestion_agent.py  ✅
│   │   ├── classification_agent.py  ✅
│   │   ├── geo_agent.py             ✅
│   │   ├── planner_agent.py         ✅
│   │   ├── coordinator_agent.py     ✅
│   │   ├── map_visualization_agent.py ✅
│   │   └── iterative_planner_agent.py ✅
│   ├── agent_tools/                 # Agent tools
│   │   ├── classification_tools.py  ✅
│   │   ├── geo_tools.py             ✅
│   │   ├── planner_tools.py         ✅
│   │   └── data_tools.py            ✅
│   ├── utils/                       # Utility functions
│   │   ├── agent_output.py          ✅ (JSON extraction)
│   │   └── vietnam_map.py           ✅ (Map visualization)
│   ├── models/                       # Data models
│   │   └── planner_output.py        ✅
│   └── core/                        # Core services
│       ├── session_memory.py        ✅
│       └── observability.py        ✅
├── mcp_servers/                     # MCP servers
│   ├── serpapi_maps.py              ✅ (with retry logic)
│   └── bing_search.py               ✅ (with retry logic)
├── data/                            # Data files
│   └── disaster_historical_knowledge.csv
├── tests/                            # Tests
│   ├── integration_test.py          ✅
│   ├── evaluation_notebook.ipynb
│   └── test_cases/
│      └── data_ingestion.evalset.json          
├── disaster_copilot_demo.ipynb     # Main demo notebook
├── .env                            # API keys
├── requirements.txt                 # Dependencies
└── README.md
```

---

## 🛠 Tools & Capabilities

### Implemented Tools

#### 1. **Google Search Tool** (Built-in ADK)
- **Type**: Native ADK tool
- **Usage**: Real-time web search for current disaster information
- **Agent**: Data Ingestion Agent
- **Purpose**: Fetch latest news, reports, and updates about disasters

#### 2. **MCP Tools** (Model Context Protocol)
- **SerpAPI Maps Server** (`mcp_servers/serpapi_maps.py`)
  - **Tool**: `search_google_maps(query, latitude, longitude, zoom)`
  - **Usage**: Find real infrastructure (hospitals, airports, shelters) near disaster regions
  - **Agent**: Geo Agent (via InfrastructureLocator sub-agent)
  - **Purpose**: Real-world infrastructure mapping for deployment planning
  - **Features**:
    - ✅ Automatic retry logic with exponential backoff (3 retries, 0.5-10s delays)
    - ✅ Error handling for network issues, timeouts, and rate limits
    - ✅ Optimized API calls (1-2 searches per region instead of 5)
    - ✅ Request timeout: 180 seconds (MCP level) + 10 seconds (API level)

#### 3. **Code Execution Tools**
- **BuiltInCodeExecutor** (Google ADK)
  - **Usage**: Python code execution for calculations
  - **Agents**: 
    - Classification Agent (StatsCalculator)
    - Geo Agent (PriorityCalculator)
    - Planner Agent (CoverageCalculator)
  - **Purpose**: Accurate statistical calculations, priority scoring, coverage metrics

#### 4. **Historical Data Tool**
- **Tool**: `load_historical_data(incident_type, country, year)`
- **Usage**: Long-term memory from CSV knowledge base
- **Agent**: Data Ingestion Agent (parallel with Google Search)
- **Purpose**: Contextualize current disasters with historical patterns

#### 5. **Map Visualization Tool**
- **Function**: `draw_vietnam_map(priority_regions, title)` (`src/utils/vietnam_map.py`)
- **Usage**: Visual map generation with highlighted priority regions
- **Agent**: Map Visualization Agent (via BuiltInCodeExecutor)
- **Features**:
  - Multiple data source fallback (local files, GADM URL, GitHub)
  - Automatic region name normalization
  - Error handling with graceful degradation
  - Returns map status and region statistics
- **Dependencies**: GeoPandas, Matplotlib, Unidecode

#### 6. **JSON Extraction Utility**
- **Function**: `extract_agent_json_output(run_result, debug=False)` (`src/utils/agent_output.py`)
- **Usage**: Extract JSON from ADK agent execution results
- **Features**:
  - Multiple extraction strategies (text parsing, code execution output, function responses)
  - Handles markdown code blocks
  - Robust error handling with informative messages
  - Debug mode for troubleshooting

---

## 🔄 Key Concepts

### 1. **Parallel Execution**
The system demonstrates parallel tool execution in the Data Ingestion Agent:

```python
# Data Ingestion Agent uses BOTH tools in parallel:
tools=[
    google_search,                    # Current data
    AgentTool(agent=historical_agent) # Historical context
]
```

**Benefits**:
- Faster data collection → **faster response → lives saved**
- Richer context (current + historical) → **better decision-making**
- Better validation of current severity against historical patterns → **accurate prioritization saves critical time**

### 2. **Loop Agent (Iterative Planning)**
The system includes an `IterativePlannerAgent` that refines plans until coverage threshold is met:

```python
from src.agents.iterative_planner_agent import create_iterative_planner_agent

agent = create_iterative_planner_agent(
    coverage_threshold=80.0,  # Target coverage %
    max_iterations=3          # Max refinement cycles
)
```

**Workflow**:
1. Initial plan generation
2. Check coverage against threshold
3. If below threshold: reallocate resources, refine plan
4. Repeat until threshold met or max iterations reached

**Output includes**:
- `iteration_count`: Number of refinement cycles
- `iteration_history`: Coverage improvements over iterations
- `coverage_achieved`: Boolean indicating success

---

## 🔧 Reliability & Performance

> 💚 **Reliability = Lives Saved**  
> Every optimization, every retry mechanism, every error handler is designed to ensure the system works when lives depend on it. System continues operating even when components fail—critical for emergency situations.

### Error Handling & Retry Logic

The system includes robust error handling with automatic retry mechanisms:

#### MCP Server Retry Configuration
- **Max Retries**: 3 attempts (optimized for MCP context)
- **Initial Delay**: 0.5 seconds
- **Exponential Backoff**: 2x multiplier (0.5s → 1s → 2s)
- **Max Delay**: 10 seconds between retries
- **Request Timeout**: 10 seconds per API call
- **MCP Timeout**: 180 seconds (accounts for multiple requests + retries)

#### Retryable Errors
- Network errors (ConnectionError, Timeout)
- HTTP 429 (Rate limiting)
- HTTP 5xx (Server errors: 500, 502, 503, 504)

#### Performance Optimizations
- **Infrastructure Searches**: Reduced from 5 to 1-2 searches per region
  - Mandatory: Airports (for all regions)
  - Optional: Hospitals (only if medical need exists or high priority)
  - Disabled: Power stations, shelters, ports (temporarily for performance)
  - **Impact**: Faster execution = faster response = lives saved
- **API Call Reduction**: ~50-70% fewer calls, 2-3x faster execution
  - **Impact**: Every second saved enables faster deployment of life-saving resources
- **Smart Path Resolution**: Automatic detection of MCP script path from multiple locations
  - **Impact**: Ensures system works reliably even in different deployment environments

---

## 📊 Observability

### Trace Table
Tracks every agent execution with:
- **Step**: Pipeline stage (data_ingestion, classification, etc.)
- **Agent**: Agent name
- **Duration**: Execution time in milliseconds
- **Input/Output Size**: Data volume metrics

### Metrics
Automatically extracted metrics:
- **Severity Distribution**: Percentage of CRITICAL/HIGH/MEDIUM/LOW messages
- **Coverage Metrics**: Average coverage %, resource utilization
- **Timing Metrics**: Per-step and total execution times

### Logging
Structured event logging:
- Agent actions
- Data volumes
- Key statistics

**Usage in Notebook**:
```python
from src.core.observability import get_observability_service

obs_service = get_observability_service()

# Start tracing
start_time = obs_service.start_trace("step_name", "AgentName")

# ... execute agent ...

# End tracing
obs_service.end_trace(start_time, "step_name", "AgentName",
                     input_data=input_data, output_data=output_data)

# Log event
obs_service.log_event("AgentName", "step_name", {"key": "value"})

# Extract metrics
obs_service.extract_severity_metrics(classification_data)
obs_service.extract_coverage_metrics(response_plan_data)

# Get reports
trace_df = obs_service.get_trace_table()
metrics = obs_service.get_metrics_summary()
summary = obs_service.get_summary_report()
```

---

## 💾 Memory & Sessions

### Session Memory Service
Manages incident-level memory across the pipeline:

```python
from src.core.session_memory import get_session_service

session_service = get_session_service(storage_path=".session_data.json")
session_id = session_service.create_session(incident_id)

# Save step results
session_service.update_step(incident_id, "data_ingestion", result_json)

# Retrieve full history
history = session_service.get_incident_history(incident_id)
```

### Memory Types

1. **Incident-Level Memory**: Complete history of each incident
   - Data ingestion results
   - Classification results
   - Geo analysis
   - Response plan
   - Final report

2. **Long-Term Knowledge**: Historical disaster data
   - CSV-based knowledge base (`data/disaster_historical_knowledge.csv`)
   - Used for context and pattern recognition

3. **Session Memory**: In-memory storage with optional persistence
   - JSON file persistence
   - Cross-run incident tracking

---

## 🧪 Integration Tests

### Running Tests
```bash
python tests/integration_test.py
```

### Test Coverage
- **JSON Structure Validation**: Validates output format for each agent
- **Pipeline Execution**: Full 5-agent pipeline test
- **Metrics Collection**: Observability metrics during test run
- **Health Checks**: Validates required fields and data types

### Test Output
- Success/failure status
- Validation errors (if any)
- Execution timings
- Metrics summary
- Trace table

---

## 🎯 TODO List

- [x] Implement **Logistics & Response Planner Agent**
- [x] Implement **Coordinator & Explanation Agent**
- [x] Implement **Map Visualization Agent**
- [x] Add observability (logging/tracing)
- [x] Add memory/session management
- [x] Create final integration test
- [x] Document tools and key concepts
- [x] Add retry logic for MCP calls with exponential backoff
- [x] Optimize infrastructure searches (reduce API calls by 50-70%)
- [x] Improve error handling and timeout management
- [x] Add comprehensive logging for debugging
- [x] Add robust JSON extraction utility with multiple strategies
- [x] Add map visualization with multiple data source fallback
- [x] Improve error handling for agent output extraction

---

## 📚 Technologies

- **Google ADK** - Agent Development Kit
- **Gemini API** - LLM models (gemini-2.0-flash-001, gemini-2.5-flash-lite)
- **SerpAPI** - Google Maps infrastructure search
- **FastMCP** - Model Context Protocol servers
- **Python** - Core language

---

## 🏆 Competition Requirements

Project created for multi-agent systems competition with requirements:
- ✅ Minimum 3 agents (implemented 5/5)
- ✅ Custom tools (classification_tools, geo_tools, planner_tools)
- ✅ Observability (logging/tracing/metrics)
- ✅ Memory & Sessions (InMemorySessionService)
- ✅ Evaluation metrics (integration tests with validation)

---

## 🌟 Key Features

> 💚 **Every feature is designed with one goal: to save lives faster.**

- **Real-time Data Collection**: Google Search integration for latest disaster information. *Faster data = faster response = lives saved.*
- **Intelligent Classification**: Multi-agent system for severity and needs assessment. *Accurate prioritization ensures critical areas get help first.*
- **Infrastructure Mapping**: SerpAPI integration for real hospital/airport locations. *Direct access to medical facilities saves critical time.*
- **Visual Map Generation**: Automated map visualization with highlighted priority regions. *Visual clarity enables faster decision-making.*
- **Automated Analysis**: Reduces manual analysis time from 2 hours to ~10 minutes. **110 minutes faster = potentially hundreds of lives saved.**
- **Modular Architecture**: Easy to extend with additional agents or tools. *Scalable to handle larger disasters and save more lives.*
- **Robust Error Handling**: Automatic retry logic with exponential backoff for API calls. *Ensures system works when lives depend on it.*
- **Performance Optimized**: Reduced infrastructure searches from 5 to 1-2 per region. *Faster execution = faster response = lives saved.*
- **Full Observability**: Comprehensive tracing, logging, and metrics collection. *Monitor performance to ensure every second counts.*
- **Session Management**: Persistent incident history across pipeline runs
- **Smart JSON Extraction**: Multiple strategies for extracting JSON from agent outputs
- **Resilient Map Data**: Multiple fallback sources for geographic data (local, GADM, GitHub). *Reliability = lives saved.*

---

## 📊 Expected Output Format
```json
{
  "incident_summary": {
    "incident_id": "Water disaster-Vietnam-2025",
    "severity": "CRITICAL",
    "total_affected": 337000,
    "deaths_missing": 102,
    "economic_loss": "$3.2B"
  },
  "region_analysis": [
    {
      "region_name": "Central Vietnam",
      "priority_score": 0.95,
      "needs": ["water", "medical", "emergency services"],
      "nearby_infrastructure": [...]
    }
  ],
  "response_plan": [...],
  "recommendations": [...]
}
```

---


## 🆕 Recent Updates & Improvements

### Version 2.1 (Latest)

#### New Features
- ✅ **Map Visualization Agent**: New agent for automated map generation
  - Visual highlighting of priority regions on Vietnam map
  - Automatic region name normalization (removes spaces and diacritics)
  - Multiple data source fallback (local files, GADM, GitHub)
  - Error handling with fallback to Geo Agent data
- ✅ **JSON Extraction Utility**: Robust utility for extracting JSON from agent outputs
  - Multiple extraction strategies (text parsing, code execution, function responses)
  - Handles markdown code blocks and embedded JSON
  - Debug mode for troubleshooting
  - Informative error messages

#### Reliability Improvements
- ✅ **Retry Logic**: Added exponential backoff retry mechanism for all MCP API calls
  - Handles network errors, timeouts, and rate limits automatically
  - Configurable retry attempts (default: 3) with smart delay calculation
- ✅ **Error Handling**: Comprehensive error handling with detailed logging
  - Network errors (ConnectionError, Timeout)
  - HTTP errors (429, 5xx)
  - API-level errors with fallback responses
  - Agent output extraction errors with fallback logic
  - Map data loading errors with multiple fallback sources

#### Performance Optimizations
- ✅ **Reduced API Calls**: Optimized infrastructure searches
  - From 5 searches per region → 1-2 searches per region
  - ~50-70% reduction in API calls
  - 2-3x faster execution time
- ✅ **Smart Timeout Management**: Increased MCP timeout to 180 seconds
  - Accounts for retry logic and multiple requests
  - Prevents premature timeout errors

#### Code Quality
- ✅ **Improved Observability**: Enhanced tracing with optional `action` parameter
- ✅ **Better Path Resolution**: Automatic MCP script path detection
- ✅ **Comprehensive Logging**: Added logging for debugging and monitoring
- ✅ **Type Safety**: Added type checking for JSON extraction (handles string/dict conversion)
- ✅ **Utility Functions**: Centralized common utilities (agent_output, vietnam_map)

#### Documentation
- ✅ **Updated Examples**: Full notebook examples with all 6 agents and observability integration
- ✅ **Error Handling Guide**: Documented retry logic and error handling
- ✅ **Performance Tips**: Added optimization guidelines
- ✅ **Map Visualization Guide**: Documented map generation and data sources

---

## 📧 Contact

Aziz - [mail](aziz.abdrakhimov@gmail.com)
Aziz - [GitHub]()

Yerma - [mail](medetovyerma@gmail.com)
Yerma - [GitHub](https://github.com/medetovyerma)

---

## 💚 Mission Statement

**Every minute saved is a life potentially saved.**

This system is built with the mission to save lives through faster, more accurate disaster response planning. By reducing analysis time from 2 hours to 10 minutes, we enable emergency responders to reach affected areas 110 minutes faster, potentially saving hundreds of lives in critical situations.

**Speed matters when lives are at stake.**