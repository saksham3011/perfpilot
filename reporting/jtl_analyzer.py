"""Read JMeter JTL files and calculate execution-level performance metrics."""

import csv
import math
import os


def analyze_jtl(jtl_file):
    """Return core performance metrics calculated from a JMeter CSV JTL file."""
    if not os.path.isfile(jtl_file):
        raise FileNotFoundError(f"JTL file not found: {jtl_file}")

    response_times = []
    timestamps = []
    successful_requests = 0
    failed_requests = 0

    with open(jtl_file, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            response_times.append(int(row["elapsed"]))
            timestamps.append(int(row["timeStamp"]))

            if row["success"].strip().lower() == "true":
                successful_requests += 1
            else:
                failed_requests += 1

    total_requests = len(response_times)
    if total_requests == 0:
        raise ValueError("The JTL file contains no result rows.")

    duration_seconds = (max(timestamps) - min(timestamps)) / 1000

    return {
        "total_requests": total_requests,
        "successful_requests": successful_requests,
        "failed_requests": failed_requests,
        "error_rate": (failed_requests / total_requests) * 100,
        "average_response_time": sum(response_times) / total_requests,
        "p95_response_time": calculate_percentile(response_times, 95),
        "p99_response_time": calculate_percentile(response_times, 99),
        "throughput": total_requests / duration_seconds if duration_seconds else 0,
    }


def calculate_percentile(values, percentile):
    """Return a percentile using the nearest-rank method."""
    if not values:
        raise ValueError("Percentile cannot be calculated from an empty list.")

    if not 0 < percentile <= 100:
        raise ValueError("Percentile must be between 1 and 100.")

    sorted_values = sorted(values)
    index = math.ceil((percentile / 100) * len(sorted_values)) - 1
    return sorted_values[index]


def display_summary(metrics):
    """Print the calculated metrics in a concise CLI-friendly format."""
    print("\nPerformance Summary")
    print("===================")
    print(f"Total Requests: {metrics['total_requests']}")
    print(f"Successful Requests: {metrics['successful_requests']}")
    print(f"Failed Requests: {metrics['failed_requests']}")
    print(f"Error Rate: {metrics['error_rate']:.2f}%")
    print(f"Average Response Time: {metrics['average_response_time']:.2f} ms")
    print(f"P95 Response Time: {metrics['p95_response_time']} ms")
    print(f"P99 Response Time: {metrics['p99_response_time']} ms")
    print(f"Throughput: {metrics['throughput']:.2f} requests/second")
