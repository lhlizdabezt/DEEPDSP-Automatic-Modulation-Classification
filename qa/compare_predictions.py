"""Recalculate the published comparison using only the Python standard library."""

import csv
import json
from collections import Counter
from pathlib import Path


RESULTS = Path(__file__).resolve().parents[1] / "results"
MODELS = ("rf", "cnn", "hybrid")
LABELS = ("BPSK", "QPSK", "8PSK", "16QAM", "2FSK", "4FSK")
SNR = range(-12, 19, 3)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare(rows, metrics):
    """Check the fixed test split and compare decisions on the same frames."""
    ids = set()
    strata = Counter()
    tables = {model: Counter() for model in MODELS}
    pairs = Counter()
    by_snr = Counter()
    changes = Counter()
    different_wrong = 0
    for row in rows:
        index = int(row["index"])
        require(0 <= index < 6600 and index not in ids, f"Invalid or repeated index {index}")
        ids.add(index)
        label, snr = row["true_label"], int(row["snr_db"])
        require(label in LABELS and snr in SNR, f"Invalid test stratum at {index}")
        strata[label, snr] += 1
        for model in MODELS:
            prediction = row[model + "_prediction"]
            require(prediction in LABELS, f"Unknown {model} prediction at {index}")
            tables[model][label, prediction] += 1
        cnn = row["cnn_prediction"] == label
        hybrid = row["hybrid_prediction"] == label
        pairs[cnn, hybrid] += 1
        by_snr[snr] += int(hybrid)
        changes[label, cnn, hybrid] += 1
        if not cnn and not hybrid:
            different_wrong += int(row["cnn_prediction"] != row["hybrid_prediction"])

    require(all(strata[c, s] == 20 for c in LABELS for s in SNR), "Expected 20 frames per class and SNR")
    correct = {}
    for model, table in tables.items():
        correct[model] = sum(table[c, c] for c in LABELS)
        f1 = []
        for c in LABELS:
            actual = sum(table[c, other] for other in LABELS)
            predicted = sum(table[other, c] for other in LABELS)
            f1.append(2 * table[c, c] / (actual + predicted))
        for key, score in (("accuracy", correct[model] / len(ids)), ("macro_f1", sum(f1) / len(f1))):
            require(abs(metrics[model][key] - score) < 1e-12, f"{model} {key} disagrees with predictions")
    for snr in SNR:
        recorded = metrics["hybrid"]["accuracy_by_snr"][str(snr)]
        require(abs(recorded - by_snr[snr] / 120) < 1e-12, f"Hybrid accuracy mismatch at {snr} dB")
    return {
        "frames": len(ids),
        "correct": correct,
        "both_correct": pairs[True, True],
        "cnn_only": pairs[True, False],
        "hybrid_only": pairs[False, True],
        "both_incorrect": pairs[False, False],
        "different_wrong_labels": different_wrong,
        "class_changes": {
            c: {"gained": changes[c, False, True], "lost": changes[c, True, False]}
            for c in LABELS
        },
        "gain_percentage_points": 100 * (correct["hybrid"] - correct["cnn"]) / len(ids),
    }


def verify_replay(rows, indices, labels, levels, predictions):
    """Check each reconstructed decision by frame index, independent of CSV order."""
    saved = {int(row["index"]): row for row in rows}
    require(len(saved) == len(rows) == len(indices) and set(saved) == set(indices), "Test IDs changed")
    require(set(predictions) == set(MODELS), "Model list changed")
    require(all(len(v) == len(indices) for v in predictions.values()), "Decision count changed")
    for pos, index in enumerate(indices):
        row = saved[index]
        require(row["true_label"] == LABELS[labels[index]], f"Label mismatch at {index}")
        require(int(row["snr_db"]) == levels[index], f"SNR mismatch at {index}")
        for name, values in predictions.items():
            require(row[name + "_prediction"] == LABELS[values[pos]], f"{name} mismatch at {index}")


def main():
    metrics = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))
    with (RESULTS / "test_predictions.csv").open(encoding="utf-8", newline="") as stream:
        print(json.dumps(compare(csv.DictReader(stream), metrics), indent=2))


if __name__ == "__main__":
    main()
