# Reproduce the modulation classification results

The [one-page comparison](results/paired.pdf) shows how the hybrid classifier gained 22 correct predictions on 1,320 synthetic test frames. This guide covers the saved results and a separate CPU replay. Run all commands from the root of the repository or the extracted replay archive.

## 1. Check the prediction table

Use Python 3.10 or later. The first command recalculates accuracy and macro F1 for all three models. The second tests missing rows, repeated IDs, invalid labels and inconsistent scores. It also swaps two frame IDs. That leaves every aggregate score intact, but the replay comparison rejects the altered table.

```sh
python -B qa/compare_predictions.py
python -B qa/test_comparison.py -v
```

Read [test_predictions.csv](results/test_predictions.csv) by frame index. Every row holds the true label, signal-to-noise ratio (SNR) in decibels and all three decisions. Each of the 66 class and SNR combinations contributes exactly 20 test frames.

## 2. Recreate the signal and model decisions

Use 64-bit Python 3.14 and install the pinned packages in an isolated environment. The following PowerShell commands place the environment beside the checkout.

```powershell
py -3.14 -m venv ..\amc-replay
..\amc-replay\Scripts\python.exe -m pip install -r qa/replay-requirements.txt
..\amc-replay\Scripts\python.exe -B qa/replay_inference.py
```

On Linux, replace the interpreter path with `../amc-replay/bin/python`. The [replay script](qa/replay_inference.py) uses the [app's signal generator](demo_app/dsp_engine.py) with the original configuration and seed from [metrics.json](results/metrics.json).

1. Generate 6,600 complex frames in the original class and SNR order. Apply the seeded permutation before selecting indices.
2. Use two stratified splits to recover 4,488 training frames, 792 validation frames and 1,320 test frames. Verify that every frame appears in exactly one partition.
3. Fit a new 400-tree random forest on 18 features per training frame. The CNN uses the [saved weights](demo_app/models/compact_iq_cnn.pt). This replay does not retrain the CNN or load the saved forest.
4. Search 21 CNN weights from 0 to 1 in steps of 0.05. Select the first maximum of macro F1 on the validation split. The selected weight is 0.55.
5. Match test rows by index. Check each label, SNR and predicted class for the forest, CNN and hybrid.

A matching run reports `test_rows_matched = 1320` and `decisions_matched = 3960`. The expected correct counts are 772, 948 and 970. These checks compare decisions. Floating-point probabilities can differ between systems.

## 3. Rebuild the figure and PDF

With Typst 0.15.1, run the following commands from the same directory. The [source](results/paired.typ) reads the prediction table and checks the counts before drawing the bars.

```sh
typst compile --ignore-system-fonts --creation-timestamp 1797724800 results/paired.typ results/paired.pdf
typst compile --ignore-system-fonts --input view=figure --ppi 192 results/paired.typ assets/readme/paired.png
```

## Troubleshooting

**Why did the frame IDs change?** Check that the generator uses the recorded seed and class order. The permutation comes after all signal and channel draws. A change to any earlier random draw can alter the later order.

**Why does a prediction differ?** Compare package versions, the checkpoint, and the preprocessing in `dsp_engine.py`. Use CPU inference with the model in evaluation mode. Keep the original CSV intact when investigating differences.

**What does the comparison establish?** It reproduces decisions on one held-out simulation split. It leaves performance on physical radio receivers unmeasured.
