"""
Simple Agent Evaluation Script

Basic metrics:
- Success rate
- Response time
- Output validation
- Field completeness
"""

import json
import time
import asyncio
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv()  # Load from .env in current directory
load_dotenv(project_root / '.env')  # Also try project root

# Import the centralized extraction utility
from src.utils.agent_output import extract_agent_json_output


class AgentEvaluator:
    """Simple evaluator for agent performance metrics."""

    def __init__(
        self,
        agent,
        test_cases_path: str,
        timeout: int = 60,
        max_retries: int = 2,
        retry_delay: int = 5
    ):
        """
        Initialize evaluator.

        Args:
            agent: Agent instance to evaluate
            test_cases_path: Path to JSON file with test cases
            timeout: Maximum time (seconds) to wait for agent response
            max_retries: Number of retry attempts on failure
            retry_delay: Delay (seconds) between retries
        """
        self.agent = agent
        self.runner = InMemoryRunner(agent=agent)
        self.test_cases = self._load_test_cases(test_cases_path)
        self.results = []
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    def _load_test_cases(self, path: str) -> List[Dict]:
        """Load test cases from JSON file."""
        with open(path, 'r') as f:
            data = json.load(f)
        return data.get('test_cases', [])

    async def run_evaluation(self) -> Dict[str, Any]:
        """
        Run evaluation on all test cases.

        Returns:
            Dictionary with evaluation metrics
        """
        print(f"Starting evaluation with {len(self.test_cases)} test cases...\n")

        for i, test_case in enumerate(self.test_cases, 1):
            print(f"[{i}/{len(self.test_cases)}] Running: {test_case['id']}")
            result = await self._evaluate_single(test_case)
            self.results.append(result)

            # Print immediate feedback
            status = "✅ PASS" if result['passed'] else "❌ FAIL"
            attempts_info = f", {result['attempts']} attempt(s)" if result['attempts'] > 1 else ""
            timeout_info = " ⏱️ TIMEOUT" if result.get('timeout_occurred') else ""
            print(f"    {status} ({result['execution_time']:.2f}s{attempts_info}{timeout_info})")
            if result['errors']:
                for error in result['errors']:
                    print(f"      - {error}")
            print()

        # Calculate metrics
        metrics = self._calculate_metrics()
        self._print_summary(metrics)

        return {
            'metrics': metrics,
            'detailed_results': self.results
        }

    async def _evaluate_single(self, test_case: Dict) -> Dict[str, Any]:
        """Evaluate a single test case with timeout and retry logic."""
        test_id = test_case['id']
        test_input = test_case['input']

        # Initialize result
        result = {
            'test_id': test_id,
            'input': str(test_input)[:100] + '...' if len(str(test_input)) > 100 else str(test_input),
            'passed': False,
            'execution_time': 0,
            'output': None,
            'errors': [],
            'attempts': 0,
            'timeout_occurred': False
        }

        # Try with retries
        for attempt in range(self.max_retries + 1):
            result['attempts'] = attempt + 1

            try:
                # Run with timeout
                start_time = time.time()

                # Convert input to string if it's a dict (for agents that accept JSON)
                agent_input = json.dumps(test_input) if isinstance(test_input, dict) else test_input

                result_events = await asyncio.wait_for(
                    self.runner.run_debug(agent_input),
                    timeout=self.timeout
                )

                execution_time = time.time() - start_time
                result['execution_time'] = execution_time

                # Extract output using centralized utility (same as demo notebook)
                if not result_events or len(result_events) == 0:
                    raise Exception("No result events returned from agent")

                output = extract_agent_json_output(result_events, debug=False)
                result['output'] = output

                # Validate output
                validation_errors = self._validate_output(output, test_case)
                result['errors'] = validation_errors
                result['passed'] = len(validation_errors) == 0

                # Success - break retry loop
                break

            except asyncio.TimeoutError:
                result['timeout_occurred'] = True
                result['execution_time'] = time.time() - start_time
                error_msg = f"Timeout after {self.timeout}s (attempt {attempt + 1}/{self.max_retries + 1})"

                if attempt < self.max_retries:
                    print(f"      ⏱️  {error_msg}, retrying in {self.retry_delay}s...")
                    await asyncio.sleep(self.retry_delay)
                else:
                    result['errors'].append(error_msg)

            except json.JSONDecodeError as e:
                error_msg = f"Invalid JSON output: {str(e)}"

                if attempt < self.max_retries:
                    print(f"      🔄 {error_msg}, retrying in {self.retry_delay}s...")
                    await asyncio.sleep(self.retry_delay)
                else:
                    result['errors'].append(error_msg)
                    result['execution_time'] = time.time() - start_time

            except Exception as e:
                error_msg = f"Execution error: {str(e)}"

                if attempt < self.max_retries:
                    print(f"      🔄 {error_msg}, retrying in {self.retry_delay}s...")
                    await asyncio.sleep(self.retry_delay)
                else:
                    result['errors'].append(error_msg)
                    result['execution_time'] = time.time() - start_time

        return result

    def _validate_output(self, output: Dict, test_case: Dict) -> List[str]:
        """Validate agent output against test case expectations."""
        errors = []

        # Check required fields
        if 'expected_fields' in test_case:
            for field in test_case['expected_fields']:
                if field not in output:
                    errors.append(f"Missing required field: {field}")

        # Check minimum message count (DataIngestionAgent)
        if 'min_messages' in test_case:
            msg_count = len(output.get('messages', []))
            if msg_count < test_case['min_messages']:
                errors.append(
                    f"Too few messages: {msg_count} "
                    f"(expected at least {test_case['min_messages']})"
                )

        # Check data quality if specified (DataIngestionAgent)
        if 'expected_data_quality' in test_case:
            actual_quality = output.get('data_quality', 'unknown')
            expected_quality = test_case['expected_data_quality']
            if actual_quality != expected_quality:
                errors.append(
                    f"Data quality mismatch: {actual_quality} "
                    f"(expected {expected_quality})"
                )

        # Check classified messages count (ClassificationAgent)
        if 'min_classified_messages' in test_case:
            msg_count = len(output.get('classified_messages', []))
            if msg_count < test_case['min_classified_messages']:
                errors.append(
                    f"Too few classified messages: {msg_count} "
                    f"(expected at least {test_case['min_classified_messages']})"
                )

        # Check severity levels (ClassificationAgent)
        # Only verify that severity_distribution exists and has valid format
        if 'expected_severity_levels' in test_case:
            if 'summary_stats' not in output:
                errors.append("Missing summary_stats field")
            elif 'severity_distribution' not in output['summary_stats']:
                errors.append("Missing severity_distribution in summary_stats")
            else:
                # Verify that all severity levels in distribution are valid
                severity_dist = output['summary_stats']['severity_distribution']
                valid_levels = test_case['expected_severity_levels']
                for level in severity_dist.keys():
                    if level not in valid_levels:
                        errors.append(
                            f"Invalid severity level '{level}' in distribution"
                        )

        # Check needs extraction (ClassificationAgent)
        if 'expected_needs' in test_case:
            all_needs = []
            for msg in output.get('classified_messages', []):
                all_needs.extend(msg.get('needs', []))
            for need in test_case['expected_needs']:
                if need not in all_needs:
                    errors.append(f"Expected need not found: {need}")

        # Check regions (GeoAgent)
        if 'min_regions' in test_case:
            region_count = len(output.get('region_analysis', []))
            if region_count < test_case['min_regions']:
                errors.append(
                    f"Too few regions: {region_count} "
                    f"(expected at least {test_case['min_regions']})"
                )

        # Check region fields (GeoAgent)
        if 'expected_region_fields' in test_case:
            for region in output.get('region_analysis', []):
                for field in test_case['expected_region_fields']:
                    if field not in region:
                        errors.append(f"Missing region field '{field}' in region: {region.get('region_name', 'unknown')}")
                        break

        # Check infrastructure (GeoAgent)
        if test_case.get('check_infrastructure'):
            has_infrastructure = False
            for region in output.get('region_analysis', []):
                if region.get('nearby_infrastructure'):
                    has_infrastructure = True
                    break
            if not has_infrastructure:
                errors.append("No infrastructure data found in any region")

        # Check response plan (PlannerAgent)
        if 'min_plan_items' in test_case:
            plan_count = len(output.get('response_plan', []))
            if plan_count < test_case['min_plan_items']:
                errors.append(
                    f"Too few plan items: {plan_count} "
                    f"(expected at least {test_case['min_plan_items']})"
                )

        # Check resource types (PlannerAgent)
        if 'expected_resource_types' in test_case:
            for plan_item in output.get('response_plan', []):
                assigned_resources = plan_item.get('assigned_resources', {})
                for resource_type in test_case['expected_resource_types']:
                    if resource_type not in assigned_resources:
                        errors.append(
                            f"Missing resource type '{resource_type}' in plan for region: {plan_item.get('region', 'unknown')}"
                        )
                        break

        # Check priority ranking (PlannerAgent)
        if test_case.get('check_priority_ranking'):
            response_plan = output.get('response_plan', [])
            for i, item in enumerate(response_plan):
                if item.get('priority_rank') != i + 1:
                    errors.append(f"Priority ranking mismatch at position {i}: expected {i+1}, got {item.get('priority_rank')}")
                    break

        return errors

    def _calculate_metrics(self) -> Dict[str, Any]:
        """Calculate aggregate metrics from results."""
        total = len(self.results)
        passed = sum(1 for r in self.results if r['passed'])
        failed = total - passed

        # Success rate
        success_rate = (passed / total * 100) if total > 0 else 0

        # Execution times
        exec_times = [r['execution_time'] for r in self.results]
        avg_time = sum(exec_times) / len(exec_times) if exec_times else 0
        min_time = min(exec_times) if exec_times else 0
        max_time = max(exec_times) if exec_times else 0

        # Retry statistics
        total_attempts = sum(r.get('attempts', 1) for r in self.results)
        retried_tests = sum(1 for r in self.results if r.get('attempts', 1) > 1)
        timeout_count = sum(1 for r in self.results if r.get('timeout_occurred', False))

        # Field completeness (for passed tests)
        passed_results = [r for r in self.results if r['passed'] and r['output']]
        field_counts = []
        for r in passed_results:
            if r['output']:
                field_counts.append(len(r['output'].keys()))

        avg_fields = sum(field_counts) / len(field_counts) if field_counts else 0

        return {
            'total_tests': total,
            'passed': passed,
            'failed': failed,
            'success_rate': success_rate,
            'avg_execution_time': avg_time,
            'min_execution_time': min_time,
            'max_execution_time': max_time,
            'avg_output_fields': avg_fields,
            'total_attempts': total_attempts,
            'retried_tests': retried_tests,
            'timeout_count': timeout_count
        }

    def _print_summary(self, metrics: Dict[str, Any]):
        """Print evaluation summary."""
        print("=" * 60)
        print("EVALUATION SUMMARY")
        print("=" * 60)
        print(f"Total Tests:       {metrics['total_tests']}")
        print(f"Passed:            {metrics['passed']} ✅")
        print(f"Failed:            {metrics['failed']} ❌")
        print(f"Success Rate:      {metrics['success_rate']:.1f}%")
        print()
        print("PERFORMANCE METRICS")
        print("-" * 60)
        print(f"Avg Execution Time: {metrics['avg_execution_time']:.2f}s")
        print(f"Min Execution Time: {metrics['min_execution_time']:.2f}s")
        print(f"Max Execution Time: {metrics['max_execution_time']:.2f}s")
        print()
        print("RELIABILITY METRICS")
        print("-" * 60)
        print(f"Total Attempts:     {metrics['total_attempts']}")
        print(f"Tests with Retries: {metrics['retried_tests']}")
        print(f"Timeouts:           {metrics['timeout_count']}")
        print()
        print("OUTPUT QUALITY")
        print("-" * 60)
        print(f"Avg Output Fields:  {metrics['avg_output_fields']:.1f}")
        print("=" * 60)

    def save_results(self, output_path: str):
        """Save detailed results to JSON file."""
        output = {
            'evaluation_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'agent_name': self.agent.name,
            'metrics': self._calculate_metrics(),
            'detailed_results': self.results
        }

        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)

        print(f"\nDetailed results saved to: {output_path}")


async def main():
    """Example usage: evaluate data ingestion agent."""
    from src.agents.data_ingestion_agent import create_data_ingestion_agent

    # Create agent
    agent = create_data_ingestion_agent()

    # Create evaluator
    evaluator = AgentEvaluator(
        agent=agent,
        test_cases_path='test_cases/data_ingestion.evalset.json'
    )

    # Run evaluation
    await evaluator.run_evaluation()

    # Save results
    evaluator.save_results('./evaluation_results.json')


if __name__ == '__main__':
    asyncio.run(main())
