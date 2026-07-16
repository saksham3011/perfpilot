"""Save execution metrics in reusable report formats."""

import csv
import json
import os


def save_summary(metrics, execution_folder):
    """Write a metrics dictionary to JSON and CSV files in an execution folder."""
    json_file = os.path.join(execution_folder, "summary.json")
    csv_file = os.path.join(execution_folder, "summary.csv")

    with open(json_file, "w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=2)

    with open(csv_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=metrics.keys())
        writer.writeheader()
        writer.writerow(metrics)

    return json_file, csv_file
