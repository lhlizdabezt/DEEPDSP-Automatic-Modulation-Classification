# YouTube Metadata

## Title

DEEPDSP-AMC | Automatic Modulation Classification with DSP, Random Forest, and a 1D CNN

## Published video

https://youtu.be/yl5Sk6plWXg

## Description

DEEPDSP-AMC is an academic Digital Signal Processing Laboratory project that classifies noisy I/Q frames into BPSK, QPSK, 8PSK, 16QAM, 2FSK, or 4FSK.

Student: Luong Hai Long, 22207056  
Class: 24DTV_DKD2  
Instructor: Huynh Quoc Thinh, M.Sc.  
Institution: VNUHCM-University of Science

PSK and QAM use root-raised-cosine pulse shaping. FSK uses phase accumulation. All six formats pass through a simulated two-ray channel with phase, frequency and timing offsets and additive white Gaussian noise.

A 400-tree random forest uses 18 signal features. A 1D CNN learns from I, Q, magnitude and the sine of the phase change between samples. Validation selected a CNN weight of 0.55.

On the same 1,320 held-out synthetic frames, the forest classified 772 correctly (58.48%), the CNN 948 (71.82%) and the hybrid 970 (73.48%). The hybrid classified 108 of 120 test frames correctly at 9 dB. Performance on radio recordings remains untested.

00:00 Project introduction  
00:25 Signal problem and dataset  
01:05 Time, constellation, and spectrum views  
01:45 Random Forest, CompactIQCNN, and fusion  
02:35 Evaluation results  
03:35 Interactive workbench demonstration  
04:30 Conclusions and next experiment

#DSP #SignalProcessing #MachineLearning #DeepLearning #WirelessCommunications

## Tags

DEEPDSP-AMC, automatic modulation classification, AMC, digital signal processing, modulation recognition, BPSK, QPSK, 8PSK, 16QAM, 2FSK, 4FSK, Random Forest, 1D CNN, deep learning, machine learning, IQ signal, AWGN, RRC filter, PyTorch, scikit-learn, Streamlit, HCMUS

## Recommended settings

- Category: Science and Technology
- Audience: Not made for children
- Embedding: Enabled
- License: Standard YouTube License
- Recording date: August 17, 2026
