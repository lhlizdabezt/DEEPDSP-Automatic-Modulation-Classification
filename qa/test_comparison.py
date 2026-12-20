"""Checks for drift in the published prediction table. Run with python -B."""
import csv
import json
import unittest
from copy import deepcopy

from compare_predictions import LABELS, MODELS, RESULTS, compare, verify_replay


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

    def test_class_changes(self):
        report = compare(self.rows, self.metrics)
        self.assertEqual(report["different_wrong_labels"], 32)
        self.assertEqual(report["class_changes"]["8PSK"], {"gained": 25, "lost": 14})
        self.assertEqual(report["class_changes"]["QPSK"], {"gained": 20, "lost": 19})
        self.assertEqual(sum(x["gained"] for x in report["class_changes"].values()), 60)
        self.assertEqual(sum(x["lost"] for x in report["class_changes"].values()), 38)

    def test_replay_integrity(self):
        indices = [int(r["index"]) for r in self.rows]
        labels = {i: LABELS.index(r["true_label"]) for i, r in zip(indices, self.rows)}
        levels = {i: int(r["snr_db"]) for i, r in zip(indices, self.rows)}
        decisions = {
            name: [LABELS.index(r[name + "_prediction"]) for r in self.rows] for name in MODELS
        }
        verify_replay(self.rows[::-1], indices, labels, levels, decisions)
        for key, replacement, message in [
            ("index", "-1", "Test IDs"),
            ("true_label", "QPSK", "Label mismatch"),
            ("snr_db", "-3", "SNR mismatch"),
            *[(name + "_prediction", "QPSK", name + " mismatch") for name in MODELS],
        ]:
            damaged = [{**self.rows[0], key: replacement}, *self.rows[1:]]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                verify_replay(damaged, indices, labels, levels, decisions)

        # Swapping two IDs preserves every aggregate score but changes the label
        # attached to each signal. Only the per-frame comparison can detect it.
        swapped = deepcopy(self.rows)
        swapped[0]["index"], swapped[1]["index"] = swapped[1]["index"], swapped[0]["index"]
        self.assertEqual(compare(swapped, self.metrics), compare(self.rows, self.metrics))
        with self.assertRaisesRegex(ValueError, "Label mismatch"):
            verify_replay(swapped, indices, labels, levels, decisions)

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
