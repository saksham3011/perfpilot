import os
from config.settings import TESTPLAN_FOLDER


def find_jmx_files():

    jmx_files = []

    for file in os.listdir(TESTPLAN_FOLDER):
        if file.endswith(".jmx"):
            jmx_files.append(file)

    return jmx_files