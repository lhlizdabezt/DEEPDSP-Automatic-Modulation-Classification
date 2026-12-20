# DEEPDSP-AMC Demo App

The Streamlit app classifies simulated radio signals. It combines a random forest trained on 18 signal features with a 1D CNN that reads I, Q, magnitude and the sine of the phase difference between consecutive samples. The CNN contributes 55% of the final class probability.

## Recommended Windows launch

Double-click `RUN_DEMO_APP.cmd`. The launcher creates an isolated `.venv`, installs the compatible dependency set, verifies imports, and opens the app. The first run needs an internet connection and may take several minutes. Later runs reuse the environment.

## Manual launch

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --requirement requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The `--requirement` or `-r` flag is required when installing from a requirements file.

Use the original project model files in `models/`. The app computes each signal and prediction when you run an experiment.

## Suggested demonstration

1. Select `16QAM`, set `SNR = 3 dB`, and keep the default seed.
2. Choose **Generate and classify**.
3. Inspect the I/Q waveform, constellation, PSD, and RF/CNN/hybrid probabilities.
4. Open the feature, channel-parameter, and execution-log tabs.
5. Choose **Sweep all six classes** for a six-frame spot check at the selected SNR.

The sweep shows six examples. For the full comparison on 1,320 synthetic test frames, follow the [replay guide](../REPLAY.md).
