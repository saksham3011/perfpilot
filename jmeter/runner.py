import subprocess
from config.settings import JMETER_BIN


def run_test_plan(jmx_file, result_file, report_folder):

    command = [
        JMETER_BIN,
        "-n",
        "-t",
        jmx_file,
        "-l",
        result_file,
        "-e",
        "-o",
        report_folder
    ]

    print("\nExecuting JMeter...\n")

    subprocess.run(command)

    print("\nExecution Completed.")