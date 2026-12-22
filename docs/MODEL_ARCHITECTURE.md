# Phase 4 | Experimental host models

Phase 9 exports this checkpoint with a versioned 64 × 4 input contract, 7/8/7/8 pooling and a portable integer kernel. See [conversion and limitations](MODEL_QUANTIZATION_REPORT.md) and [embedded architecture](EDGE_AI_ARCHITECTURE.md).

[Dataset](DATASET_GUIDE.md) ? [Synthetic evaluation](MODEL_EVALUATION.md) ? [Charts](phase4-synthetic.html)

Only Python 3.11 standard-library modules and WiShield code are used. No library, weights or third-party training data were installed. The two saved models were trained solely on software fixtures. No safety or medical use.

## Commands

In PowerShell from WiShield, choose an unused output name. The runner refuses to reuse a run directory. Existing models from this evaluation are in runs/phase4. Run folders are ignored by Git.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -B -m wishield.ml.run train --out runs/new-study --seed 17
& $py -B -m wishield.ml.run infer runs/new-study/forest.json
& $py -B -m wishield.ml.run infer runs/new-study/cnn.json --confidence 0.55 --quiet-windows 3
& $py -B -m wishield.ml.run train --help
```

Training saves forest.json and cnn.json including ordered labels, input contract, settings, source and learned weights. The CNN file is the best validation checkpoint. metrics.json includes losses, session splits, counts, policy and benchmark data. Synthetic runs also produce timeline.json and report.html. Inference reads trusted JSON models, checks preprocessing and source compatibility and prints one JSON object per window. With no --data it uses the separate 256-frame simulated pulse demo. Use --data for annotated recordings. Never connect the output to an alert service.

## Input and classifiers

Use four amplitude channels for bins 2 to 5 at 50 logical samples/s. Each 64 by 4 window spans 1.28 s with a 16-sample hop. Compute amplitude directly from validated I/Q. Retain transient peaks without centered denoising. No label, participant ID, room, seed, elapsed session position or device metadata enters the predictors.

- **Random Forest.** For the mean amplitude trace compute population SD, range, median, RMS, maximum absolute first difference, mean absolute first difference and end-minus-start. Add mean across-carrier SD, the strongest positive FFT bin frequency and sums of squared Hann amplitude in (0,2], (2,6] and (6,25] Hz. These band features are relative descriptors. Reuse WiShield's statistics and FFT. Bootstrap each tree, draw a random feature subset per node, maximize weighted Gini reduction and average leaf class fractions. Defaults are --trees 32, --depth 9, --leaf 2 and --candidates 4.
- **1D-CNN.** Fixed normalization (amplitude - 64)/16 avoids fitting on evaluation data. A valid temporal convolution with eight filters of width five across four channels and stride two produces 30 by 8 responses. ReLU and four temporal maximum-pooling regions per filter produce 32 values. A dense softmax layer produces eight scores. Convolution has 168 parameters and the output layer has 264. Original mini-batch Adam and explicit backpropagation optimize cross-entropy. Defaults are --filters 8, --lr 0.01, --batch 16, --epochs 24, --patience 5. Save each improvement in validation loss. Stop after the patience interval and reload the best weights for testing.
- **Deployment boundary.** The default 432 scalar parameters would take 1728 bytes as packed float32 weights alone. JSON bytes, runtime storage and working memory are different quantities. No quantization, firmware integration, runtime selection or target inference measurement occurred. Shared RAM, activation buffers, numeric parity and timing still require measurement.

## Event decisions

The offline engine advances through each recording independently. Policy defaults are experimental. Maximum score below 0.55 yields unknown. Scores are uncalibrated. A fall-like prediction must also have an amplitude change of at least 22 arbitrary units over eight frames. A candidate needs three subsequent consecutive low-variation tails (last 16 frames, population SD at most 3) within 4 seconds. At 50 Hz these tails cover 0.96 logical seconds. This is a signal proxy for inactivity, not confirmed human posture. Lying down alone cannot arm an event.

On confirmation emit a review-only record with source, session, event ID, trigger and confirmation times, trigger score and quiet-window count. Suppress duplicates for 15 seconds within the recording. Invalid data, score problems or broken cadence reset pending evidence. Recreate the detector on a session or clock reset. The detector does not persist cooldown across restarts. Change remaining thresholds with the Policy dataclass. Operational thresholds and emergency escalation are outside Phase 4.

## Phase 5 calibration boundary

[Engine.process](../wishield/calibration/engine.py) keeps the original recording and raw Detector output intact alongside advisory weighted inference. [Calibration gates](ADAPTIVE_CALIBRATION.md) operate on complete clips. The [room holdouts](CROSS_ROOM_EVALUATION.md) retrain forests for each transform independently of the saved-model replay path.

## Phase 6 replay

[Bathroom mode](BATHROOM_INTERFERENCE_MITIGATION.md) uses frozen snapshots, independent raw and filtered detectors and a temporal confirmation policy. [Synthetic tests](ROBUSTNESS_EVALUATION.md) compare four configurations with a frozen CNN.

## Phase 7 emergency boundary

The [alert bridge](../wishield/alerts/bridge.py) consumes raw and temporal evidence from a completed replay and separates monitoring faults from potential falls. The [local scheduler](EMERGENCY_SYSTEM_ARCHITECTURE.md) uses simulated transports only.
