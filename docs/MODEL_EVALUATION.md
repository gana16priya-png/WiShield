# Phase 4 | Synthetic benchmark only

**No people, physical rooms, fall observations or ESP32-S3 inference measurements.** This is a controlled software check using eight handcrafted pattern families. It cannot estimate human fall detection reliability. [Open charts and confusion matrices](phase4-synthetic.html).

## Protocol and actual results, 2026-12-20

Used CPython 3.11.0 in the project venv. From WiShield ran `python -B -m wishield.ml.run train --out runs/phase4` and repeated with runs/phase4-repeat using the same venv interpreter. Default seed 17. Twenty synthetic generator groups produced 160 clips. Split before windowing into 96 training, 32 validation and 32 test clips. Three overlapping windows per clip gave 288, 96 and 96 windows respectively. There are only four distinct held-out clips per class. Each test window receives one unthresholded top-class prediction. No ensemble selection on test results.

| Test-window statistic | Random Forest | 1D-CNN |
|---|---:|---:|
| Correct | 88/96 | 91/96 |
| Accuracy | 91.67% | 94.79% |
| Precision, macro | 91.96% | 94.84% |
| Recall, macro | 91.67% | 94.79% |
| F1, macro | 91.65% | 94.78% |
| Fall-like sensitivity | 9/12 (75%) | 12/12 (100%) |
| Fall-like specificity | 81/84 (96.43%) | 84/84 (100%) |
| False positives / negatives | 3 / 3 | 0 / 0 |
| Saved JSON bytes including configuration | 22,098 | 9,085 |
| First run host median / p95 ms | 5.229 / 6.747 | 0.789 / 1.085 |
| Repeat host median / p95 ms | 7.609 / 9.042 | 1.408 / 1.607 |

Precision, recall and F1 are equal-weight means across eight classes, with zero for undefined precision. Sensitivity is TP/(TP+FN) and specificity TN/(TN+FP) for fall_like versus all others. The matrices in the report use true rows and predicted columns. All three forest false positives were walking and three fall-like windows were mistaken for walking. Both models confused two lying-down windows with sitting. The CNN additionally assigned three sitting windows to lying down.

One warm-up prediction per model, then perf_counter_ns around each single-window host call including RF features or CNN scaling and convolution. Excludes validation, magnitude conversion, I/O and event logic. The reported p95 is the sorted value at floor(0.95 times (n-1)). Timing varies with host load. This Python runtime comparison does not predict embedded latency.

The CNN reached the 24-epoch limit. Early stopping did not trip. Epoch 20 had the lowest validation loss (0.125023, training 0.097997). Both runs yielded identical serialized models, folds, loss histories, non-timing metrics and timelines. Reloading the exported dataset and models reproduced both confusion matrices. Scripts, configuration and output meanings are in [model architecture](MODEL_ARCHITECTURE.md) and [dataset guide](DATASET_GUIDE.md).

## Event check and interpretation

The evaluated 96-frame clips are too short for a complete trigger plus three subsequent quiet windows. Window counts above are not alert counts. A separate synthetic 256-frame demonstration uses seed -777 with a pulse centered at 2.56 logical seconds. The forest armed at 2.54 s and the CNN at 2.86 s. Both emitted one review record at 3.82 s. This is an illustration of state transitions, not event-level validation. The synthetic timeline has no real emergency recipients.

The CNN fits these generated patterns better on this split, but the same mathematical stimulus definitions recur across folds. Overlap creates correlated windows. Unknown is represented by one noise family. No generalization ranking, false alarms per hour, response time or production threshold can be inferred. Future evaluation needs independently annotated longer sequences, varied confounders, participant and room holdouts, event matching and uncertainty estimates. No room adaptation was implemented.
