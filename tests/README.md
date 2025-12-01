# Agent Evaluation

Simple evaluation system for AgentForge agents.

## Quick Start

```bash
# Run evaluation for ALL agents
python tests/evaluate_all_agents.py

# Run evaluation for a single agent
python tests/evaluate_agent.py

# With custom settings
python tests/evaluate_all_agents.py --timeout 180 --max-retries 3
```

## Available Agents for Testing

✅ **DataIngestionAgent** - disaster data collection
✅ **ClassificationAgent** - message classification by severity and extraction needs
✅ **GeoAgent** - regional analysis and infrastructure search
✅ **PlannerAgent** - resource planning and deployment

## Basic Metrics

The script automatically calculates:

1. **Success Rate** - percentage of successful tests
2. **Response Time** - average/min/max execution time
3. **Reliability** - number of retry attempts and timeouts
4. **Output Quality** - average number of fields in response

## Configuration Parameters

```python
from src.agents.your_agent import create_your_agent

agent = create_your_agent()

evaluator = AgentEvaluator(
    agent=agent,
    test_cases_path='tests/test_cases/your_agent.evalset.json',
    timeout=60,        # Timeout in seconds (default: 60)
    max_retries=2,     # Number of retry attempts (default: 2)
    retry_delay=5      # Delay between retries in seconds (default: 5)
)

await evaluator.run_evaluation()
evaluator.save_results('tests/results.json')
```

## Test Case Format

Create a JSON file with test cases:

```json
{
  "test_cases": [
    {
      "id": "test_case_name",
      "input": "input string for agent",
      "expected_fields": ["field1", "field2"],
      "min_messages": 5,
      "expected_data_quality": "high"
    }
  ]
}
```

### Test Case Parameters

- `id` - unique test identifier
- `input` - input data for the agent
- `expected_fields` - list of required fields in response
- `min_messages` (optional) - minimum number of messages
- `expected_data_quality` (optional) - expected data quality level

## Sample Output - Single Agent

```bash
python tests/evaluate_agent.py
```

```
Starting evaluation with 2 test cases...

[1/2] Running: test_vietnam_flooding
    ✅ PASS (12.34s)

[2/2] Running: test_earthquake_pakistan
    ❌ FAIL (45.67s, 2 attempt(s))
      - Too few messages: 2 (expected at least 3)

============================================================
EVALUATION SUMMARY
============================================================
Total Tests:       2
Passed:            1 ✅
Failed:            1 ❌
Success Rate:      50.0%

PERFORMANCE METRICS
------------------------------------------------------------
Avg Execution Time: 29.01s
Min Execution Time: 12.34s
Max Execution Time: 45.67s

RELIABILITY METRICS
------------------------------------------------------------
Total Attempts:     3
Tests with Retries: 1
Timeouts:           0

OUTPUT QUALITY
------------------------------------------------------------
Avg Output Fields:  8.0
============================================================
```

## Sample Output - All Agents

```bash
python tests/evaluate_all_agents.py
```

```
================================================================================
MULTI-AGENT EVALUATION
================================================================================
Testing 4 agents with timeout=120s, max_retries=2

================================================================================
[1/4] EVALUATING: DataIngestionAgent
================================================================================

[1/2] Running: test_vietnam_flooding
    ✅ PASS (15.2s)
...

================================================================================
OVERALL SUMMARY - ALL AGENTS
================================================================================

DataIngestionAgent:
  Tests: 2 | Passed: 2 ✅ | Failed: 0 ❌
  Success Rate: 100.0%
  Avg Time: 14.5s

ClassificationAgent:
  Tests: 2 | Passed: 2 ✅ | Failed: 0 ❌
  Success Rate: 100.0%
  Avg Time: 28.3s

GeoAgent:
  Tests: 2 | Passed: 1 ✅ | Failed: 1 ❌
  Success Rate: 50.0%
  Avg Time: 45.2s
  Retried: 1

PlannerAgent:
  Tests: 2 | Passed: 2 ✅ | Failed: 0 ❌
  Success Rate: 100.0%
  Avg Time: 18.7s

--------------------------------------------------------------------------------
TOTALS:
  Total Tests: 8
  Total Passed: 7 ✅
  Total Failed: 1 ❌
  Overall Success Rate: 87.5%
================================================================================
```

## Results

Detailed results are saved to a JSON file:

```json
{
  "evaluation_timestamp": "2025-12-01 19:30:00",
  "agent_name": "DataIngestionAgent",
  "metrics": {
    "total_tests": 2,
    "passed": 1,
    "success_rate": 50.0,
    ...
  },
  "detailed_results": [
    {
      "test_id": "test_case_1",
      "passed": true,
      "execution_time": 12.34,
      "attempts": 1,
      "output": {...},
      "errors": []
    }
  ]
}
```

## Adding New Agents

### Step 1: Create Test Cases

Create file `tests/test_cases/your_agent.evalset.json`:

```json
{
  "test_cases": [
    {
      "id": "test_your_agent_basic",
      "input": "your input data or JSON object",
      "expected_fields": ["field1", "field2"],
      "min_messages": 5
    }
  ]
}
```

### Step 2: Add Agent to evaluate_all_agents.py

Edit `agent_configs` in [evaluate_all_agents.py](evaluate_all_agents.py):

```python
agent_configs = [
    # ... existing agents ...
    {
        'name': 'YourAgent',
        'agent_factory': create_your_agent,
        'test_cases_path': 'test_cases/your_agent.evalset.json',
        'results_path': './results_your_agent.json'
    }
]
```

### Step 3: Run Tests

```bash
python tests/evaluate_all_agents.py
```

## Agent-Specific Checks

### DataIngestionAgent
- `min_messages` - minimum number of messages
- `expected_data_quality` - data quality level ("high", "medium", "low")

### ClassificationAgent
- `min_classified_messages` - minimum number of classified messages
- `expected_severity_levels` - list of severity levels
- `expected_needs` - list of expected needs

### GeoAgent
- `min_regions` - minimum number of regions
- `expected_region_fields` - required region fields
- `check_infrastructure` - verify infrastructure presence

### PlannerAgent
- `min_plan_items` - minimum number of plan items
- `expected_resource_types` - list of resource types
- `check_priority_ranking` - verify priority ranking correctness