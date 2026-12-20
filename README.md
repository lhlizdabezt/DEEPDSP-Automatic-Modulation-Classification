<div align="center">

![DEEPDSP AMC project banner](assets/deepdsp-amc-banner.svg)

# DEEPDSP-AMC

Automatic modulation classification from simulated I/Q samples

[![Validation](https://github.com/lhlizdabezt/DEEPDSP-Automatic-Modulation-Classification/actions/workflows/validate.yml/badge.svg)](https://github.com/lhlizdabezt/DEEPDSP-Automatic-Modulation-Classification/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/lhlizdabezt/DEEPDSP-Automatic-Modulation-Classification?display_name=tag&style=flat-square)](https://github.com/lhlizdabezt/DEEPDSP-Automatic-Modulation-Classification/releases)
![Python](https://img.shields.io/badge/Python-3.14-315f9f?style=flat-square&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.11-ee4c2c?style=flat-square&logo=pytorch&logoColor=white)
![Classes](https://img.shields.io/badge/modulation_classes-6-07818e?style=flat-square)
![Test frames](https://img.shields.io/badge/test_frames-1320-18794e?style=flat-square)

[Report](reports/24DTV_DKD2_22207056_LuongHaiLong_BanMoTa_DoAn_AMC.pdf) | [Executed notebook](notebooks/24DTV_DKD2_22207056_LuongHaiLong_SourceCode_AMC.ipynb) | [Demo video](https://youtu.be/yl5Sk6plWXg) | [Latest release](https://github.com/lhlizdabezt/DEEPDSP-Automatic-Modulation-Classification/releases/latest)

</div>

DEEPDSP-AMC identifies six digital modulation formats from 256 complex samples. A random forest uses 18 signal features. A one-dimensional convolutional neural network (CNN) learns from the in-phase and quadrature samples, their magnitude, and the sine of the phase change between samples.

On **1,320 held-out synthetic frames**, combining the two models gave 970 correct predictions. The CNN alone got 948 right. The [one-page comparison](results/paired.pdf) shows which classes benefited. Performance on radio recordings remains untested.

## System design

```mermaid
flowchart TD
    A[PSK and QAM symbols] --> B[Root-raised-cosine filter]
    C[FSK tones] --> D[Continuous phase accumulation]
    B --> E[Two-ray channel with offsets and noise]
    D --> E
    E --> F[18 signal features]
    E --> G[Four sample channels]
    F --> H[Random forest]
    G --> I[1D CNN]
    H --> J[Weighted class probabilities]
    I --> J
    J --> K[Predicted modulation]
```

The [signal generator](demo_app/dsp_engine.py) produces 100 frames per class at each of 11 signal-to-noise ratios (SNRs) from −12 to 18 dB. All six formats use eight samples per symbol. Each frame passes through a two-ray channel with frequency, phase and timing offsets, followed by additive white Gaussian noise. The classifiers receive no SNR labels.

The experiment used 4,488 frames for training, 792 for validation and 1,320 for testing. Each split preserved the class and SNR proportions. The best validation macro F1 score among 21 candidate mixtures gave a weight of 0.55 for the CNN and 0.45 for the forest.

## Test results

| Method | Correct out of 1,320 | Accuracy | Macro F1 |
|---|---:|---:|---:|
| Random forest, 400 trees | 772 | 58.48% | 58.17% |
| CompactIQCNN, 81,030 parameters | 948 | 71.82% | 72.01% |
| Hybrid | **970** | **73.48%** | **73.40%** |

### Which predictions changed?

The hybrid corrected 60 CNN errors and introduced 38 new errors. The net gain was **22 of 1,320 frames**, or **1.67 percentage points** calculated before rounding. Of the 312 frames that both models missed, they chose different wrong labels on 32.

[![Correct predictions by modulation class. Combining the models produced 11 more correct 8PSK decisions and one more correct QPSK decision across 220 test frames per class.](assets/readme/paired.png)](results/paired.pdf)

Confusion between QPSK and 8PSK accounted for 134 of the hybrid model’s 350 errors. Signal quality also mattered. It classified 34 of 120 frames correctly at −12 dB, 108 of 120 at 9 dB and 112 of 120 at 18 dB.

<table>
  <tr>
    <td width="50%"><img src="assets/readme/accuracy_by_snr.png" alt="Hybrid, CNN, and Random Forest test accuracy by SNR"></td>
    <td width="50%"><img src="assets/readme/hybrid_confusion_matrix.png" alt="Normalized confusion matrix for the hybrid classifier"></td>
  </tr>
  <tr>
    <td align="center"><sub>Test accuracy across the documented SNR grid.</sub></td>
    <td align="center"><sub>Row-normalized hybrid confusion matrix on the fixed test split.</sub></td>
  </tr>
</table>

## Reproduce the comparison

1. From the repository root, run `python -B qa/compare_predictions.py` with Python 3.10 or later. This standard-library check reads the [predictions](results/test_predictions.csv) and recomputes the [metrics](results/metrics.json).
2. To reconstruct all 6,600 frames and reproduce the predictions, follow the [CPU replay guide](REPLAY.md). It covers the Python environment, independent forest fit, saved CNN weights, validation search, and checks against each test frame.
3. To train both models from the beginning, use the [executed notebook](#reproduce-the-notebook). A fresh training run may differ across platforms.

## Interactive workbench

![DEEPDSP AMC Streamlit workbench](assets/readme/demo_app_english.png)

The app generates one frame from the displayed seed. Change the SNR to inspect how the constellation and predicted class probabilities change. The app runs the two saved models for each request.

### Windows quick start

1. Install 64-bit Python 3.14.
2. Open `demo_app`.
3. Double-click `RUN_DEMO_APP.cmd`.
4. Wait for the isolated environment to install on the first run.
5. Open `http://localhost:8501` if the browser does not open automatically.

To start the app manually, open PowerShell at the repository root.

```powershell
cd demo_app
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --requirement requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Reproduce the notebook

Use a separate checkout and open PowerShell at the repository root. This keeps regenerated figures and model files apart from the submission.

```powershell
py -3.14 -m venv ..\deepdsp-env
..\deepdsp-env\Scripts\python.exe -m pip install --requirement requirements.txt
..\deepdsp-env\Scripts\python.exe -m ipykernel install --user --name deepdsp-amc
..\deepdsp-env\Scripts\python.exe -m jupyter nbconvert --execute --to notebook --output replay.ipynb --output-dir .. --ExecutePreprocessor.kernel_name=deepdsp-amc notebooks\24DTV_DKD2_22207056_LuongHaiLong_SourceCode_AMC.ipynb
```

The original run used Python 3.14.3 and PyTorch 2.11 on the CPU. The notebook selects CUDA when available. Exact package versions are pinned in [requirements.txt](requirements.txt).

## Repository map

| Path | Purpose |
|---|---|
| `notebooks/` | Executed research notebook with embedded outputs |
| `src/` | Linear Python export of the notebook workflow |
| `demo_app/` | English Streamlit interface, inference engine, and compressed models |
| `results/` | Per-class comparison, metrics, training history and test predictions |
| `assets/figures/` | Original report figures retained for auditability |
| `assets/readme/` | English figures and interface capture used here |
| `report/` | Typst source for the submitted academic report |
| `reports/` | Final 44-page A4 report PDF |
| `qa/` | Frame comparison and repository checks |
| `docs/` | Video metadata, demonstration script, and supporting guidance |

Course-submission artifacts retain their original language and formatting to preserve provenance. Public documentation, the app interface, repository metadata, and release notes use US English.

## Validation

From a clean checkout, use a Python environment outside the repository for these checks.

```powershell
py -3.14 -m pip install pypdf pillow
py -3.14 -B qa\test_comparison.py -v
py -3.14 -B qa\validate_repository.py
```

The validator checks saved notebook outputs, model files, report text, images and test predictions. Run the [separate replay](REPLAY.md) to verify inference.

## Limitations

The experiment uses a single synthetic split with 120 test frames per SNR. A receiver test would need independent, labeled radio captures spanning multiple devices and channel conditions, with the model weights and decision rule fixed in advance.

## Frequently asked questions

<details>
<summary><strong>Does the model use SNR as an input feature?</strong></summary>

No. SNR controls signal generation and dataset stratification. The classifiers receive only signal-derived DSP features or the four-channel frame tensor.
</details>

<details>
<summary><strong>Why combine Random Forest and CNN outputs?</strong></summary>

The forest uses whole-frame statistics such as amplitude variation and spectral spread. The CNN learns patterns in the sequence of samples. The weighted average improved accuracy on this test split.
</details>

<details>
<summary><strong>Are the app results precomputed?</strong></summary>

No. `infer_frame` generates the signal, computes all representations, calls `predict_proba`, runs the CNN under `torch.inference_mode`, and fuses the probabilities for each request.
</details>

<details>
<summary><strong>Can these numbers be quoted as real-radio performance?</strong></summary>

No. Cite them only as results for the documented synthetic experiment. Real-radio performance requires a separate SDR dataset and evaluation protocol.
</details>

## Author

Luong Hai Long developed this individual project for the Digital Signal Processing Laboratory at the University of Science, Vietnam National University Ho Chi Minh City.

[LinkedIn](https://www.linkedin.com/in/lhlizdabezt) | [YouTube](https://www.youtube.com/@lhlizdabezt) | [Facebook](https://www.facebook.com/wageseadrake) | [Instagram](https://www.instagram.com/lhlizdabezt) | [TikTok](https://www.tiktok.com/@wageseadrake) | [Email](mailto:luonghailong.work@gmail.com)

[University email](mailto:22207056@student.hcmus.edu.vn) | [+84 988 114 708](tel:+84988114708) | [WhatsApp](https://wa.me/84988114708) | [Zalo](https://zalo.me/84988114708)

## Citation

Use the metadata in [CITATION.cff](CITATION.cff) and identify the repository version or release tag. See [NOTICE.md](NOTICE.md) for the academic-scope boundary.
