"""Replay the synthetic test split with saved CNN weights and a refitted forest."""

import csv
import json
import sys

import numpy as np
import torch
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from compare_predictions import LABELS, RESULTS, SNR, compare, require, verify_replay

APP = RESULTS.parent / "demo_app"
sys.path.insert(0, str(APP))
import dsp_engine as engine  # noqa: E402


def generate(config, seed):
    """Regenerate frames in notebook order, including its final permutation."""
    require(tuple(config["classes"]) == LABELS == engine.CLASSES, "Class order changed")
    require(tuple(config["snr_db"]) == tuple(SNR), "SNR grid changed")
    require(config["frames_per_class_snr"] == 100, "Unexpected number of frames")
    require(config["frame_len"] == engine.FRAME_LEN, "Frame length changed")
    require(config["samples_per_symbol"] == engine.SAMPLES_PER_SYMBOL, "Sample rate changed")
    require(config["rrc_rolloff"] == engine.RRC_ROLLOFF, "Pulse shape changed")
    require(config["rrc_span_symbols"] == engine.RRC_SPAN_SYMBOLS, "Filter span changed")
    rng = np.random.default_rng(seed)
    frames, labels, levels = [], [], []
    for class_id, label in enumerate(LABELS):
        for snr in SNR:
            channel = engine.ChannelConfig(snr_db=snr)
            for _ in range(config["frames_per_class_snr"]):
                clean = engine.generate_clean_frame(label, rng)
                received, _ = engine.apply_channel(clean, channel, rng)
                frames.append(received)
                labels.append(class_id)
                levels.append(snr)
    order = rng.permutation(len(frames))
    return np.stack(frames)[order], np.array(labels)[order], np.array(levels)[order]


def split(labels, levels, config, seed):
    strata = np.array([f"{label}_{snr}" for label, snr in zip(labels, levels)])
    pool, test = train_test_split(
        np.arange(len(labels)), stratify=strata, test_size=config["test_fraction"], random_state=seed
    )
    train, validation = train_test_split(
        pool, stratify=strata[pool], test_size=config["val_fraction_of_train"], random_state=seed
    )
    merged = np.concatenate((train, validation, test))
    require(np.array_equal(np.sort(merged), np.arange(len(labels))), "Invalid split")
    return train, validation, test


def load_cnn(seed, config):
    checkpoint = torch.load(APP / "models/compact_iq_cnn.pt", map_location="cpu", weights_only=True)
    require(checkpoint["seed"] == seed, "Checkpoint seed changed")
    saved = dict(checkpoint["config"])
    for field in ("classes", "snr_db"):
        saved[field] = list(saved[field])
    require(saved == config, "Checkpoint configuration changed")
    require(tuple(checkpoint["classes"]) == LABELS, "Checkpoint class order changed")
    model = engine.CompactIQCNN(len(LABELS))
    model.load_state_dict(checkpoint["state_dict"])
    return model.eval()


@torch.inference_mode()
def cnn_probabilities(model, frames, batch_size):
    inputs = torch.from_numpy(engine.cnn_tensor(frames))
    return torch.cat([model(batch).softmax(dim=1) for batch in inputs.split(batch_size)]).numpy()


def replay():
    metrics = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))
    config, seed = metrics["config"], metrics["seed"]
    torch.set_num_threads(min(4, torch.get_num_threads()))
    cnn = load_cnn(seed, config)
    frames, labels, levels = generate(config, seed)
    train, validation, test = split(labels, levels, config, seed)
    sizes = {"train": len(train), "validation": len(validation), "test": len(test)}
    require(sizes == metrics["split_sizes"], "Partition sizes changed")

    features = np.stack([engine.dsp_features(frame) for frame in frames])
    require(features.shape == (6600, 18) and np.isfinite(features).all(), "Invalid features")
    forest = make_pipeline(
        StandardScaler(),
        RandomForestClassifier(
            n_estimators=400, min_samples_leaf=2, max_features="sqrt",
            class_weight="balanced_subsample", n_jobs=2, random_state=seed,
        ),
    )
    forest.fit(features[train], labels[train])

    # Select the CNN weight on validation frames before scoring the test split.
    rf_val = forest.predict_proba(features[validation])
    cnn_val = cnn_probabilities(cnn, frames[validation], config["batch_size"])
    grid = np.linspace(0.0, 1.0, 21)
    scores = [
        f1_score(labels[validation], (a * cnn_val + (1 - a) * rf_val).argmax(1), average="macro")
        for a in grid
    ]
    alpha = float(grid[np.argmax(scores)])
    require(alpha == metrics["hybrid"]["alpha_cnn_selected_on_validation"], "CNN weight changed")
    require(alpha == engine.DEFAULT_ALPHA_CNN, "App and validation weights disagree")

    rf_test = forest.predict_proba(features[test])
    cnn_test = cnn_probabilities(cnn, frames[test], config["batch_size"])
    predictions = {
        "rf": rf_test.argmax(1),
        "cnn": cnn_test.argmax(1),
        "hybrid": (alpha * cnn_test + (1 - alpha) * rf_test).argmax(1),
    }
    with (RESULTS / "test_predictions.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    summary = compare(rows, metrics)
    verify_replay(rows, test, labels, levels, predictions)
    return {
        "partition_sizes": sizes,
        "validation_cnn_weight": alpha,
        "test_rows_matched": len(rows),
        "decisions_matched": len(test) * len(predictions),
        "correct": summary["correct"],
    }


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
