"""Checks for drift in the published prediction table. Run with python -B."""
import csv
import json
import unittest
from copy import deepcopy

from compare_predictions import RESULTS, compare


class TestComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (RESULTS / "test_predictions.csv").open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.metrics = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))

    def test_order_does_not_change_results(self):
        report = compare(reversed(self.rows), self.metrics)
        self.assertEqual(report["correct"], {"cnn": 948, "rf": 772, "hybrid": 970})
        self.assertEqual((report["cnn_only"], report["hybrid_only"]), (38, 60))
        self.assertAlmostEqual(report["gain_percentage_points"], 100 * 22 / 1320)

    def test_missing_row(self):
        with self.assertRaisesRegex(ValueError, "20 frames"):
            compare(self.rows[1:], self.metrics)

    def test_corrupt_row(self):
        for field, value, expected in [
            ("index", self.rows[1]["index"], "repeated index"),
            ("true_label", "BPSK", "20 frames"),
            ("snr_db", "2", "Invalid test stratum"),
            ("hybrid_prediction", "other", "Unknown hybrid"),
            ("cnn_prediction", "QPSK", "cnn accuracy"),
            ("rf_prediction", "QPSK", "rf accuracy"),
        ]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, expected):
                compare([{**self.rows[0], field: value}, *self.rows[1:]], self.metrics)

    def test_metric_drift(self):
        metrics = deepcopy(self.metrics)
        metrics["hybrid"]["accuracy_by_snr"]["0"] = 1.0
        with self.assertRaisesRegex(ValueError, "at 0 dB"):
            compare(self.rows, metrics)


if __name__ == "__main__":
    unittest.main()
