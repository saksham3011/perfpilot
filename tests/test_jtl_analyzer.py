import os
import tempfile
import unittest

from reporting.jtl_analyzer import analyze_jtl, calculate_percentile


class JtlAnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.temporary_file = tempfile.NamedTemporaryFile(
            mode="w", suffix=".jtl", delete=False, newline="", encoding="utf-8"
        )
        self.temporary_file.write(
            "timeStamp,elapsed,label,success\n"
            "1000,100,Login,true\n"
            "2000,200,Launch,false\n"
            "3000,300,Overview,true\n"
            "4000,400,Summary,true\n"
        )
        self.temporary_file.close()

    def tearDown(self):
        os.remove(self.temporary_file.name)

    def test_analyze_jtl_calculates_core_metrics(self):
        metrics = analyze_jtl(self.temporary_file.name)

        self.assertEqual(metrics["total_requests"], 4)
        self.assertEqual(metrics["successful_requests"], 3)
        self.assertEqual(metrics["failed_requests"], 1)
        self.assertEqual(metrics["error_rate"], 25)
        self.assertEqual(metrics["average_response_time"], 250)
        self.assertEqual(metrics["p95_response_time"], 400)
        self.assertEqual(metrics["p99_response_time"], 400)
        self.assertAlmostEqual(metrics["throughput"], 4 / 3)

    def test_calculate_percentile_rejects_empty_values(self):
        with self.assertRaises(ValueError):
            calculate_percentile([], 95)


if __name__ == "__main__":
    unittest.main()
