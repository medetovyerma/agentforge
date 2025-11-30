# 🚨 Disaster Response Multi-Agent Copilot

**Goal:** Reduce disaster analysis time from **2 hours to 10 minutes** using a multi-agent system built with Google ADK.

---

## 📋 Project Overview

A multi-agent system for automated disaster analysis and response plan generation. The system uses sequential agent architecture where each agent solves a specialized task.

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
```

---



##  Current Status

### Implemented Agents (5/5) ✅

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
import json

# Step 1: Data Ingestion
agent1 = create_data_ingestion_agent()
runner1 = InMemoryRunner(agent=agent1)
result1 = await runner1.run_debug("Flooding-Vietnam-November-2025", verbose=True)
result1_json = extract_agent_json_output(result1)

# Step 2: Classification
agent2 = create_classification_agent()
runner2 = InMemoryRunner(agent=agent2)
result2 = await runner2.run_debug(json.dumps(result1_json), verbose=True)
result2_json = extract_agent_json_output(result2)

# Step 3: Geo & Impact
agent3 = create_geo_agent()
runner3 = InMemoryRunner(agent=agent3)
result3 = await runner3.run_debug(json.dumps(result2_json), verbose=True)
result3_json = extract_agent_json_output(result3)

# Step 4: Logistics & Response Planner
agent4 = create_planner_agent()
runner4 = InMemoryRunner(agent=agent4)
result4 = await runner4.run_debug(json.dumps(result3_json), verbose=True)
result4_json = extract_agent_json_output(result4)

# Step 5: Coordinator & Explanation (Final Report)
agent5 = create_coordinator_agent()
runner5 = InMemoryRunner(agent=agent5)
# Combine all previous outputs
all_outputs = {
    "data_ingestion": result1_json,
    "classification": result2_json,
    "geo_analysis": result3_json,
    "response_plan": result4_json
}
result5 = await runner5.run_debug(json.dumps(all_outputs), verbose=True)
result5_json = extract_agent_json_output(result5)

print(result5.text)  # Final executive summary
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
│   │   └── iterative_planner_agent.py ✅
│   ├── agent_tools/                 # Agent tools
│   │   ├── classification_tools.py  ✅
│   │   ├── geo_tools.py             ✅
│   │   ├── planner_tools.py         ✅
│   │   └── data_tools.py            ✅
│   └── core/                        # Core services
│       ├── session_memory.py        ✅
│       └── observability.py        ✅
├── mcp_servers/                     # MCP servers
│   └── serpapi_maps.py              ✅
├── data/                            # Data files
│   └── disaster_historical_knowledge.csv
├── tests/                            # Tests
│   ├── integration_test.py          ✅
│   ├── evaluation_notebook.ipynb
│   └── test_cases/
│      └── data_ingestion.evalset.json          
├── notebooks_kaggle/                # Course notebooks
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
- Faster data collection
- Richer context (current + historical)
- Better validation of current severity against historical patterns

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
trace_df = obs_service.get_trace_table()
metrics = obs_service.get_metrics_summary()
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
- [x] Add observability (logging/tracing)
- [x] Add memory/session management
- [x] Create final integration test
- [x] Document tools and key concepts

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

- **Real-time Data Collection**: Google Search integration for latest disaster information
- **Intelligent Classification**: Multi-agent system for severity and needs assessment
- **Infrastructure Mapping**: SerpAPI integration for real hospital/airport locations
- **Automated Analysis**: Reduces manual analysis time from 2 hours to ~10 minutes
- **Modular Architecture**: Easy to extend with additional agents or tools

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


## 📧 Contact

Aziz - [mail](aziz.abdrakhimov@gmail.com)
Aziz - [GitHub]()

Yerma - [mail](medetovyerma@gmail.com)
Yerma - [GitHub](https://github.com/medetovyerma)