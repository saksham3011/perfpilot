from config.settings import PROJECT_NAME, VERSION, JMETER_BIN
from utils.file_utils import check_file_exists
from utils.jmx_utils import find_jmx_files


def start_application():
    print("===================================")
    print(f"       Welcome to {PROJECT_NAME}")
    print(f"          Version {VERSION}")
    print("===================================")

    if check_file_exists(JMETER_BIN):
        print("[OK] JMeter Found")
    else:
        print("[ERROR] JMeter Not Found")
        return None

    print("\nSearching for Test Plans...")

    jmx_files = find_jmx_files()

    if len(jmx_files) == 0:
        print("[ERROR] No JMX files found.")
        return None

    print("\nAvailable Test Plans:\n")

    for index, file in enumerate(jmx_files, start=1):
        print(f"{index}. {file}")

    return jmx_files
