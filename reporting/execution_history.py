"""Discover and display saved PerfPilot execution summaries."""

import json
import os


def get_execution_history(output_folder):
    """Return saved executions, newest first, from timestamped output folders."""
    if not os.path.isdir(output_folder):
        return []

    executions = []
    for folder_name in os.listdir(output_folder):
        execution_folder = os.path.join(output_folder, folder_name)
        summary_file = os.path.join(execution_folder, "summary.json")

        if not os.path.isfile(summary_file):
            continue

        with open(summary_file, encoding="utf-8") as file:
            metrics = json.load(file)

        executions.append(
            {
                "name": folder_name,
                "metrics": metrics,
                "report_file": os.path.join(execution_folder, "report", "index.html"),
            }
        )

    return sorted(executions, key=lambda execution: execution["name"], reverse=True)


def display_execution_history(executions):
    """Print a readable summary table for prior executions."""
    if not executions:
        print("\nNo execution history found.")
        return

    print("\nExecution History")
    print("=" * 100)
    print(f"{'Execution':<38} {'Requests':>10} {'Errors':>10} {'Average':>14} {'P95':>12}")
    print("-" * 100)

    for execution in executions:
        metrics = execution["metrics"]
        print(
            f"{execution['name']:<38} "
            f"{metrics['total_requests']:>10} "
            f"{metrics['error_rate']:>9.2f}% "
            f"{metrics['average_response_time']:>11.2f} ms "
            f"{metrics['p95_response_time']:>8} ms"
        )
        print(f"  HTML report: {execution['report_file']}")
