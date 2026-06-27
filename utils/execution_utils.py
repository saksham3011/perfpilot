import os
from datetime import datetime
from config.settings import OUTPUT_FOLDER


def create_execution_folder(test_name):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    execution_name = f"{test_name}_{timestamp}"

    execution_folder = os.path.join(OUTPUT_FOLDER, execution_name)

    report_folder = os.path.join(execution_folder, "report")

    os.makedirs(report_folder, exist_ok=True)

    result_file = os.path.join(execution_folder, "results.jtl")

    log_file = os.path.join(execution_folder, "execution.log")

    return execution_folder, report_folder, result_file, log_file