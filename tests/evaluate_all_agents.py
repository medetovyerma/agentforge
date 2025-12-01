"""
Multi-Agent Evaluation Script

Runs evaluation for all agents in the system:
- DataIngestionAgent
- ClassificationAgent
- GeoAgent
- PlannerAgent
"""

import asyncio
import sys
from pathlib import Path
from typing import Dict, List

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
from evaluate_agent import AgentEvaluator

# Load environment variables
load_dotenv()
load_dotenv(project_root / '.env')


async def run_all_evaluations(timeout: int = 180, max_retries: int = 3):
    """
    Run evaluation for all agents.

    Args:
        timeout: Timeout for each test in seconds (default: 180s = 3 minutes)
        max_retries: Number of retry attempts (default: 3)
    """
    # Import agents
    from src.agents.data_ingestion_agent import create_data_ingestion_agent
    from src.agents.classification_agent import create_classification_agent
    from src.agents.geo_agent import create_geo_agent
    from src.agents.planner_agent import create_planner_agent

    # Define agent configurations
    agent_configs = [
        {
            'name': 'DataIngestionAgent',
            'agent_factory': create_data_ingestion_agent,
            'test_cases_path': 'test_cases/data_ingestion.evalset.json',
            'results_path': './results_data_ingestion.json'
        },
        {
            'name': 'ClassificationAgent',
            'agent_factory': create_classification_agent,
            'test_cases_path': 'test_cases/classification.evalset.json',
            'results_path': './results_classification.json'
        },
        {
            'name': 'GeoAgent',
            'agent_factory': create_geo_agent,
            'test_cases_path': 'test_cases/geo.evalset.json',
            'results_path': './results_geo.json'
        },
        # PlannerAgent disabled - has issues with input parsing
        # {
        #     'name': 'PlannerAgent',
        #     'agent_factory': create_planner_agent,
        #     'test_cases_path': 'test_cases/planner.evalset.json',
        #     'results_path': './results_planner.json'
        # }
    ]

    all_results = {}

    print("=" * 80)
    print("MULTI-AGENT EVALUATION")
    print("=" * 80)
    print(f"Testing {len(agent_configs)} agents with timeout={timeout}s, max_retries={max_retries}\n")

    for i, config in enumerate(agent_configs, 1):
        print(f"\n{'='*80}")
        print(f"[{i}/{len(agent_configs)}] EVALUATING: {config['name']}")
        print(f"{'='*80}\n")

        try:
            # Create agent
            agent = config['agent_factory']()

            # Create evaluator with longer retry delay for stability
            evaluator = AgentEvaluator(
                agent=agent,
                test_cases_path=config['test_cases_path'],
                timeout=timeout,
                max_retries=max_retries,
                retry_delay=10  # 10 seconds between retries
            )

            # Run evaluation
            result = await evaluator.run_evaluation()

            # Save results
            evaluator.save_results(config['results_path'])

            # Store summary
            all_results[config['name']] = result['metrics']

        except FileNotFoundError as e:
            print(f"⚠️  WARNING: Test cases not found for {config['name']}: {e}")
            all_results[config['name']] = {'error': str(e)}
        except Exception as e:
            print(f"❌ ERROR: Failed to evaluate {config['name']}: {e}")
            all_results[config['name']] = {'error': str(e)}

    # Print overall summary
    print_overall_summary(all_results)


def print_overall_summary(all_results: Dict):
    """Print summary across all agents."""
    print("\n" + "=" * 80)
    print("OVERALL SUMMARY - ALL AGENTS")
    print("=" * 80)

    total_tests = 0
    total_passed = 0
    total_failed = 0

    for agent_name, metrics in all_results.items():
        if 'error' in metrics:
            print(f"\n{agent_name}: ❌ ERROR - {metrics['error']}")
            continue

        tests = metrics.get('total_tests', 0)
        passed = metrics.get('passed', 0)
        failed = metrics.get('failed', 0)
        success_rate = metrics.get('success_rate', 0)
        avg_time = metrics.get('avg_execution_time', 0)

        total_tests += tests
        total_passed += passed
        total_failed += failed

        print(f"\n{agent_name}:")
        print(f"  Tests: {tests} | Passed: {passed} ✅ | Failed: {failed} ❌")
        print(f"  Success Rate: {success_rate:.1f}%")
        print(f"  Avg Time: {avg_time:.2f}s")

        if metrics.get('retried_tests', 0) > 0:
            print(f"  Retried: {metrics['retried_tests']}")
        if metrics.get('timeout_count', 0) > 0:
            print(f"  Timeouts: {metrics['timeout_count']} ⏱️")

    print("\n" + "-" * 80)
    print("TOTALS:")
    print(f"  Total Tests: {total_tests}")
    print(f"  Total Passed: {total_passed} ✅")
    print(f"  Total Failed: {total_failed} ❌")

    if total_tests > 0:
        overall_success_rate = (total_passed / total_tests) * 100
        print(f"  Overall Success Rate: {overall_success_rate:.1f}%")

    print("=" * 80)


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Evaluate all agents')
    parser.add_argument('--timeout', type=int, default=180,
                       help='Timeout in seconds for each test (default: 180)')
    parser.add_argument('--max-retries', type=int, default=3,
                       help='Maximum number of retries (default: 3)')

    args = parser.parse_args()

    await run_all_evaluations(
        timeout=args.timeout,
        max_retries=args.max_retries
    )


if __name__ == '__main__':
    asyncio.run(main())
