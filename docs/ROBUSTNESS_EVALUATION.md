# Phase 6 synthetic event comparison

[Offline charts](phase6-synthetic.html). Run from WiShield with the Phase 4 CNN and a new output directory.

    .\.venv\Scripts\python.exe -B -m wishield.bathroom.evaluate --out runs/phase6-verified

metrics.json contains per-recording outcomes, timings and pulse ratios. report.html includes simulated shower spectra and a PCA failure. Fall score is the maximum raw or processed score.

## Protocol

Frozen Phase 4 CNN. Separate calibration seed 620000. For effect index j in the [generator table](INTERFERENCE_MATHEMATICS.md) and activity index k in empty room, walking, sitting, lying down and fall-like, seed = 630000 + 10j + k. Each of 50 independent recordings is replayed identically across arms. No training on these sessions. Checked 520 valid test windows against 480 Phase 4 windows with no exact duplicate. The generator is shared. No physical room or participant independence is established.

One event per positive recording. The first confirmation from 2.40 s through clip end matches the constructed disturbance centered at 2.56 s. Earlier or additional confirmations are false alarms. Precision uses all emitted confirmations. FPR counts negative recordings with a confirmation divided by 40. FNR counts misses divided by 10. Delay is median matched window end minus 2.40 s. Ten recordings failed validation through loss or jitter, including two positives counted as misses. Invalid negatives remain in the denominator. Coverage was 40/50.

| Arm | TP | FN | False alarms | Recall | Precision | F1 | FPR | FNR | Delay ms | Host ms | Peak retained |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A Original | 4 | 6 | 0 | .40 | 1 | .571 | 0 | .60 | 1420 | 29.25 | 100% |
| B Calibrated | 7 | 3 | 0 | .70 | 1 | .824 | 0 | .30 | 1420 | 37.25 | 66.70% |
| C Adaptive filter | 7 | 3 | 0 | .70 | 1 | .824 | 0 | .30 | 1420 | 37.66 | 98.63% |
| D Calibrated, adaptive and temporal | 8 | 2 | 2 | .80 | .80 | .800 | .05 | .20 | 1100 | 38.31 | 65.37% |

A uses the original detector. B and C score their processed path alone for comparison. D preserves both. Host times are single-run medians per clip including common diagnostics and rejected clips, excluding model loading and input generation. D added 9.06 ms over A on this host. Peak retained is median processed/raw maximum eight-frame mean-amplitude change ratio in frames 96–159 across eight usable positives. It includes interference and scaling.

## Single-filter comparison

Each row uses C with the named filter. Weighting uses baseline weights only. No standalone filter emitted a false alarm in this test.

| Method | Detected / 10 | Peak retained | Median host ms |
|---|---:|---:|---:|
| Adaptive | 7 | 98.63% | 37.77 |
| Haar | 4 | 98.56% | 37.26 |
| PCA | 0 | 1.36% | 54.83 |
| Weight | 4 | 86.07% | 36.20 |
| Frequency | 6 | 97.17% | 60.21 |
| Robust median | 8 | 93.64% | 38.99 |

D caught tap and shower positives but falsely confirmed walking with door and drift overlays. B and C caught tap and missed shower. The median filter tied D on recall here. Selecting it using these outcomes requires independent follow-up. PCA suppressed the common pulse. One trial per combination, scripted timing and correlated windows severely limit inference. No physical performance or false-alarm-per-hour claim is justified.
