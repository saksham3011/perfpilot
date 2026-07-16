import csv
import json
import os
import tempfile
import unittest

from reporting.summary_writer import save_summary


class SummaryWriterTests(unittest.TestCase):
    def setUp(self):
        self.execution_folder = tempfile.TemporaryDirectory()
        self.metrics = {
            "total_requests": 4,
            "error_rate": 25.0,
            "p95_response_time": 400,
        }

    def tearDown(self):
        self.execution_folder.cleanup()

    def test_save_summary_creates_json_and_csv_files(self):
        json_file, csv_file = save_summary(
            self.metrics, self.execution_folder.name
        )

        with open(json_file, encoding="utf-8") as file:
            self.assertEqual(json.load(file), self.metrics)

        with open(csv_file, newline="", encoding="utf-8") as file:
            row = next(csv.DictReader(file))

        self.assertEqual(row["total_requests"], "4")
        self.assertEqual(row["error_rate"], "25.0")
        self.assertTrue(os.path.isfile(csv_file))


if __name__ == "__main__":
    unittest.main()
