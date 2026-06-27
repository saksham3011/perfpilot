from core.app import start_application
from jmeter.runner import run_test_plan
from utils.execution_utils import create_execution_folder
from config.settings import TESTPLAN_FOLDER
import os

jmx_files = start_application()

if jmx_files is None:
    exit()

choice = int(input("\nSelect Test Plan: "))

selected_jmx = jmx_files[choice - 1]

test_name = os.path.splitext(selected_jmx)[0]

jmx_path = os.path.join(TESTPLAN_FOLDER, selected_jmx)

execution_folder, report_folder, result_file, log_file = create_execution_folder(test_name)

run_test_plan(
    jmx_path,
    result_file,
    report_folder
)

with open(log_file, "w") as log:
    log.write(f"Test Plan : {selected_jmx}\n")
    log.write(f"Result File : {result_file}\n")
    log.write(f"HTML Report : {report_folder}\n")
    log.write("Status : Completed\n")

print("\nExecution Folder:")
print(execution_folder)