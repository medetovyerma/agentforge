"""
Integration tests for disaster response multi-agent system
Tests full pipeline with JSON structure validation and metrics
"""
import json
import sys
import os
import asyncio
from typing import Dict, Any

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from google.adk.runners import InMemoryRunner
from src.agents.data_ingestion_agent import create_data_ingestion_agent
from src.agents.classification_agent import create_classification_agent
from src.agents.geo_agent import create_geo_agent
from src.agents.planner_agent import create_planner_agent
from src.agents.coordinator_agent import create_coordinator_agent
from src.core.observability import get_observability_service
from src.core.session_memory import get_session_service


def extract_agent_json_output(run_result) -> Dict[str, Any]:
    """Extract JSON from agent run result"""
    import re
    
    if not run_result:
        raise ValueError("Execution result is empty.")
    
    final_event = run_result[-1]
    
    try:
        raw_text = final_event.content.parts[0].text
    except AttributeError:
        raise ValueError("Failed to extract text from the final agent event.")
    
    clean_json_string = re.sub(r"```json|```", "", raw_text, flags=re.IGNORECASE).strip()
    
    try:
        return json.loads(clean_json_string)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")


def validate_data_ingestion_output(data: Dict) -> tuple[bool, list]:
    """Validate data ingestion agent output"""
    errors = []
    required_fields = ["incident_id", "incident_type", "country", "year", "messages"]
    
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if "messages" in data:
        if not isinstance(data["messages"], list):
            errors.append("messages must be a list")
        elif len(data["messages"]) == 0:
            errors.append("messages list cannot be empty")
    
    return len(errors) == 0, errors


def validate_classification_output(data: Dict) -> tuple[bool, list]:
    """Validate classification agent output"""
    errors = []
    required_fields = ["incident_id", "classified_messages", "summary_stats"]
    
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if "summary_stats" in data:
        stats = data["summary_stats"]
        if "severity_distribution" not in stats:
            errors.append("summary_stats must contain severity_distribution")
    
    return len(errors) == 0, errors


def validate_geo_output(data: Dict) -> tuple[bool, list]:
    """Validate geo agent output"""
    errors = []
    required_fields = ["incident_id", "region_analysis", "total_regions_affected"]
    
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if "region_analysis" in data:
        regions = data["region_analysis"]
        if not isinstance(regions, list):
            errors.append("region_analysis must be a list")
        elif len(regions) == 0:
            errors.append("region_analysis cannot be empty")
        else:
            # Validate region structure
            for i, region in enumerate(regions):
                if "region_name" not in region:
                    errors.append(f"Region {i} missing region_name")
                if "priority_score" not in region:
                    errors.append(f"Region {i} missing priority_score")
    
    return len(errors) == 0, errors


def validate_planner_output(data: Dict) -> tuple[bool, list]:
    """Validate planner agent output"""
    errors = []
    required_fields = ["incident_id", "response_plan", "total_regions_in_plan"]
    
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if "response_plan" in data:
        plan = data["response_plan"]
        if not isinstance(plan, list):
            errors.append("response_plan must be a list")
        elif len(plan) == 0:
            errors.append("response_plan cannot be empty")
    
    return len(errors) == 0, errors


def validate_coordinator_output(data: Dict) -> tuple[bool, list]:
    """Validate coordinator agent output"""
    errors = []
    required_fields = [
        "incident_summary", "key_findings", "response_plan_summary",
        "decision_rationale", "recommendations", "timestamp"
    ]
    
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    return len(errors) == 0, errors


async def run_integration_test(incident_id: str = "Flooding-Vietnam-November-2025", verbose: bool = False):
    """Run full integration test of the pipeline"""
    
    print(f"\n{'='*80}")
    print(f"INTEGRATION TEST: {incident_id}")
    print(f"{'='*80}\n")
    
    # Initialize services
    obs_service = get_observability_service()
    session_service = get_session_service()
    obs_service.clear()
    
    session_id = session_service.create_session(incident_id)
    print(f"Created session: {session_id}\n")
    
    results = {}
    errors = []
    
    try:
        # Step 1: Data Ingestion
        print("Step 1: Data Ingestion Agent...")
        start_time = obs_service.start_trace("data_ingestion", "DataIngestionAgent")
        agent1 = create_data_ingestion_agent()
        runner1 = InMemoryRunner(agent=agent1)
        result1 = await runner1.run_debug(incident_id, verbose=verbose)
        result1_json = extract_agent_json_output(result1)
        
        is_valid, validation_errors = validate_data_ingestion_output(result1_json)
        if not is_valid:
            errors.extend([f"Data Ingestion: {e}" for e in validation_errors])
        
        obs_service.end_trace(start_time, "data_ingestion", "DataIngestionAgent", 
                            input_data=incident_id, output_data=result1_json)
        session_service.update_step(incident_id, "data_ingestion", result1_json)
        results["data_ingestion"] = result1_json
        print(f"✓ Data Ingestion completed ({len(result1_json.get('messages', []))} messages)\n")
        
        # Step 2: Classification
        print("Step 2: Classification Agent...")
        start_time = obs_service.start_trace("classification", "ClassificationAgent")
        agent2 = create_classification_agent()
        runner2 = InMemoryRunner(agent=agent2)
        result2 = await runner2.run_debug(json.dumps(result1_json), verbose=verbose)
        result2_json = extract_agent_json_output(result2)
        
        is_valid, validation_errors = validate_classification_output(result2_json)
        if not is_valid:
            errors.extend([f"Classification: {e}" for e in validation_errors])
        
        obs_service.end_trace(start_time, "classification", "ClassificationAgent",
                            input_data=result1_json, output_data=result2_json)
        obs_service.extract_severity_metrics(result2_json)
        session_service.update_step(incident_id, "classification", result2_json)
        results["classification"] = result2_json
        print(f"✓ Classification completed\n")
        
        # Step 3: Geo Analysis
        print("Step 3: Geo & Impact Agent...")
        start_time = obs_service.start_trace("geo_analysis", "GeoAgent")
        agent3 = create_geo_agent()
        runner3 = InMemoryRunner(agent=agent3)
        result3 = await runner3.run_debug(json.dumps(result2_json), verbose=verbose)
        result3_json = extract_agent_json_output(result3)
        
        is_valid, validation_errors = validate_geo_output(result3_json)
        if not is_valid:
            errors.extend([f"Geo Analysis: {e}" for e in validation_errors])
        
        obs_service.end_trace(start_time, "geo_analysis", "GeoAgent",
                            input_data=result2_json, output_data=result3_json)
        session_service.update_step(incident_id, "geo_analysis", result3_json)
        results["geo_analysis"] = result3_json
        print(f"✓ Geo Analysis completed ({result3_json.get('total_regions_affected', 0)} regions)\n")
        
        # Step 4: Response Planner
        print("Step 4: Logistics & Response Planner...")
        start_time = obs_service.start_trace("response_planning", "PlannerAgent")
        agent4 = create_planner_agent()
        runner4 = InMemoryRunner(agent=agent4)
        result4 = await runner4.run_debug(json.dumps(result3_json), verbose=verbose)
        result4_json = extract_agent_json_output(result4)
        
        is_valid, validation_errors = validate_planner_output(result4_json)
        if not is_valid:
            errors.extend([f"Response Planning: {e}" for e in validation_errors])
        
        obs_service.end_trace(start_time, "response_planning", "PlannerAgent",
                            input_data=result3_json, output_data=result4_json)
        obs_service.extract_coverage_metrics(result4_json)
        session_service.update_step(incident_id, "response_plan", result4_json)
        results["response_plan"] = result4_json
        print(f"✓ Response Planning completed ({result4_json.get('total_regions_in_plan', 0)} regions in plan)\n")
        
        # Step 5: Coordinator
        print("Step 5: Coordinator & Explanation Agent...")
        start_time = obs_service.start_trace("coordination", "CoordinatorAgent")
        agent5 = create_coordinator_agent()
        runner5 = InMemoryRunner(agent=agent5)
        all_outputs = {
            "data_ingestion": result1_json,
            "classification": result2_json,
            "geo_analysis": result3_json,
            "response_plan": result4_json
        }
        result5 = await runner5.run_debug(json.dumps(all_outputs), verbose=verbose)
        result5_json = extract_agent_json_output(result5)
        
        is_valid, validation_errors = validate_coordinator_output(result5_json)
        if not is_valid:
            errors.extend([f"Coordinator: {e}" for e in validation_errors])
        
        obs_service.end_trace(start_time, "coordination", "CoordinatorAgent",
                            input_data=all_outputs, output_data=result5_json)
        session_service.update_step(incident_id, "final_report", result5_json)
        results["final_report"] = result5_json
        print(f"✓ Coordination completed\n")
        
        # Generate observability report
        obs_summary = obs_service.get_summary_report()
        trace_df = obs_service.get_trace_table()
        
        print(f"\n{'='*80}")
        print("TEST RESULTS SUMMARY")
        print(f"{'='*80}\n")
        
        print(f"✓ All 5 agents executed successfully")
        print(f"✓ Total execution time: {obs_summary['trace_summary'].get('total_duration_ms', 0):.2f} ms")
        print(f"✓ Total events logged: {obs_summary['total_events']}")
        
        if trace_df is not None and not trace_df.empty:
            print(f"\nStep Timings:")
            for step, timing_data in obs_summary['trace_summary'].get('steps', {}).items():
                print(f"  {step}: {timing_data.get('mean', 0):.2f} ms (avg)")
        
        print(f"\nMetrics:")
        metrics = obs_summary['metrics_summary']
        if 'critical_percentage' in metrics:
            print(f"  Critical messages: {metrics['critical_percentage']['mean']:.1f}%")
        if 'average_coverage' in metrics:
            print(f"  Average coverage: {metrics['average_coverage']['mean']:.1f}%")
        if 'resource_utilization' in metrics:
            print(f"  Resource utilization: {metrics['resource_utilization']['mean']:.1f}%")
        
        if errors:
            print(f"\n⚠ Validation Errors ({len(errors)}):")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"\n✓ All JSON structures validated successfully")
        
        return {
            "success": len(errors) == 0,
            "errors": errors,
            "results": results,
            "observability": obs_summary,
            "trace_table": trace_df.to_dict('records') if trace_df is not None and not trace_df.empty else []
        }
        
    except Exception as e:
        print(f"\n✗ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "errors": [str(e)],
            "results": results
        }


if __name__ == "__main__":
    # Run test
    result = asyncio.run(run_integration_test(verbose=False))
    print(f"\nTest {'PASSED' if result['success'] else 'FAILED'}")



