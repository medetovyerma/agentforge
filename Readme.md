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

### Implemented Agents (3/5)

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

### Agents In Development (2/5)

#### 4. 🚚 **Logistics & Response Planner** ⏳ TODO
- **Task:** Create response plan with resource allocation
- **Input:** Output from Geo Agent
- **Output:** Response plan (top-5 regions, resources, coverage)
- **Files:** `src/agents/planner_agent.py` (to be created)

#### 5. 🗣 **Coordinator & Explanation Agent** ⏳ TODO
- **Task:** Generate final report and explain decisions
- **Input:** Outputs from all 4 agents
- **Output:** Executive summary + recommendations
- **Files:** `src/agents/coordinator_agent.py` (to be created)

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

# Step 1: Data Ingestion
agent1 = create_data_ingestion_agent()
runner1 = InMemoryRunner(agent=agent1)
result1 = await runner1.run_debug("Flooding-Vietnam-November-2025", verbose=True) # example of disaster request

# Step 2: Classification
agent2 = create_classification_agent()
runner2 = InMemoryRunner(agent=agent2)
result2 = await runner2.run_debug(result1.text, verbose=True)

# Step 3: Geo & Impact
agent3 = create_geo_agent()
runner3 = InMemoryRunner(agent=agent3)
result3 = await runner3.run_debug(result2.text, verbose=True)

print(result3.text)




#Step 4. TODO

#Step 5.  TODO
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
│   │   ├── planner_agent.py         ⏳ TODO
│   │   └── coordinator_agent.py     ⏳ TODO
│   └── agent_tools/                 # Agent tools
│       ├── classification_tools.py  ✅
│       └── geo_tools.py             ✅
├── mcp_servers/                     # MCP servers
│   └── serpapi_maps.py              ✅
├── data/                            # Data files
│   └── disaster_historical_knowledge.csv
├── tests/                            # Tests
│   └── evaluation_notebook.ipynb
│   └── test_cases
│      └── data_ingestion.evalset.json          
├── notebooks_kaggle/                # Course notebooks
├── disaster_copilot_demo.ipynb     # Main demo notebook
├── .env                            # API keys
├── requirements.txt                 # Dependencies
└── README.md
```

---

## 🎯 TODO List

- [ ] Implement **Logistics & Response Planner Agent**
- [ ] Implement **Coordinator & Explanation Agent**
- [ ] Add observability (logging/tracing)
- [ ] Add memory/session management
- [ ] Create final integration test
- [ ] Document each agent separately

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
- ✅ Minimum 3 agents (implemented 3/5)
- ✅ Custom tools (classification_tools, geo_tools)
- ✅ Observability (partial - verbose logging)
- ⏳ Memory & Sessions (TODO)
- ⏳ Evaluation metrics (TODO)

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