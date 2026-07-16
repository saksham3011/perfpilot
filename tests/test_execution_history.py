import json
import os
import tempfile
import unittest

from reporting.execution_history import get_execution_history


class ExecutionHistoryTests(unittest.TestCase):
    def setUp(self):
        self.output_folder = tempfile.TemporaryDirectory()
        self.old_execution = os.path.join(self.output_folder.name, "Login_2026-07-01_10-00-00")
        self.new_execution = os.path.join(self.output_folder.name, "Login_2026-07-02_10-00-00")
        os.makedirs(self.old_execution)
        os.makedirs(self.new_execution)

        for execution_folder, total_requests in (
            (self.old_execution, 10),
            (self.new_execution, 20),
        ):
            with open(
                os.path.join(execution_folder, "summary.json"), "w", encoding="utf-8"
            ) as file:
                json.dump({"total_requests": total_requests}, file)

    def tearDown(self):
        self.output_folder.cleanup()

    def test_get_execution_history_returns_newest_execution_first(self):
        executions = get_execution_history(self.output_folder.name)

        self.assertEqual(len(executions), 2)
        self.assertEqual(executions[0]["name"], "Login_2026-07-02_10-00-00")
        self.assertEqual(executions[0]["metrics"]["total_requests"], 20)


if __name__ == "__main__":
    unittest.main()
