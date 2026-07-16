from core.app import start_application
from jmeter.runner import run_test_plan
from reporting.jtl_analyzer import analyze_jtl, display_summary
from reporting.summary_writer import save_summary
from reporting.execution_history import display_execution_history, get_execution_history
from utils.execution_utils import create_execution_folder
from config.settings import OUTPUT_FOLDER, TESTPLAN_FOLDER
import os

print("\n1. Run a test plan")
print("2. View execution history")
menu_choice = input("\nSelect an option: ").strip()

if menu_choice == "2":
    display_execution_history(get_execution_history(OUTPUT_FOLDER))
    exit()

if menu_choice != "1":
    print("Invalid option.")
    exit()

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

if os.path.exists(result_file):
    metrics = analyze_jtl(result_file)
    display_summary(metrics)
    json_file, csv_file = save_summary(metrics, execution_folder)
    print(f"Summary JSON: {json_file}")
    print(f"Summary CSV: {csv_file}")

with open(log_file, "w") as log:
    log.write(f"Test Plan : {selected_jmx}\n")
    log.write(f"Result File : {result_file}\n")
    log.write(f"HTML Report : {report_folder}\n")
    log.write("Status : Completed\n")

print("\nExecution Folder:")
print(execution_folder)
