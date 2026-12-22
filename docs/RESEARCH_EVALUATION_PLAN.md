# Frozen evaluation procedure

[Version snapshot](../experiments/phase10a/versions.json) · [Blank records](../experiments/phase10a/templates.json) · [Firmware hashes](phase9-manifest.json)

From WiShield, Python 3.11.0, isolated .venv and .venv/edge per [conversion guide](TINYML_DEPLOYMENT_GUIDE.md). Reproduce a **synthetic software check** with five virtual groups, 40 activity sessions and five independent quiet sessions. UUIDs, host timestamps and timings change. Seeds and sample order are fixed. Use a fresh output path each time.

    $py = '.\.venv\Scripts\python.exe'
    $root = & $py -B -m wishield.research.smoke
    if ($LASTEXITCODE) { throw 'Simulation failed' }
    & $py -B -m wishield.research.evaluate --data "$root/data/clips.jsonl" --baselines "$root/quiet/clips.jsonl" --verified-vacant --run "$root/v1" --out "$root/report"

For future approved private data, assign $root to the encrypted study path. $activity and $quiet are ordered arrays of reviewed full session directory names from separate manifests. Only attest vacancy after independent verification. Require one continuous clip per scored trial, observer-confirmed onset, sufficient lead and follow-up, no restart ambiguity or protocol violations. Verify approval and exclusions independently before running. Keep logs inside protected storage.

    & $py -B -m wishield.research.train --sessions $quiet --out "$root/quiet"
    & $py -B -m wishield.research.train --sessions $activity --out "$root/data"
    & $py -B -m wishield.research.train --data "$root/data/clips.jsonl" --authorized-data --seed 17 --epochs 24 --loro --out "$root/v1"

Stop on each failure. Use the evaluation command above after fitting. No automatic deployment. Preserve run.json with model, preprocessing, versions, split assignments, history, hashes, scores and host timings. New data or model requires a new output version. The deployed C candidate remains 901. Changing weights requires new ID, decoder changes, independent parity review and a new build.

## Quality and leakage controls

Validate WS1 CRC, sequence, timestamps, manifest identity, 50 Hz and channel 6 during acquisition. Segment at faults, pauses and annotations. Exclude segments shorter than 64, refuse clipping, flat carriers, cumulative jitter over 4 ms, inconsistent labels, duplicate windows, mixed sources and physical minima below −85 dBm. Inspect exclusion rates by condition. Strict timing and RSSI may bias usable data. No interpolation. Retain recorded evidence of all failures, missed onsets and lost monitored time. Compare intended trials against retained clips before reporting.

Use bins 2–5, 64 frames, stride 16. Split connected session, participant and room groups before windowing, require ≥3 components and all eight labels per fold. For marked positive classification keep windows containing onset. Balance only training by seeded oversampling. Fit forest and CNN, select CNN on validation, calibrate INT8 ranges only on training. Report held-out multiclass confusion, accuracy, macro precision, recall, F1 and binary fall counts. Forest leave-one-room-out excludes all matching participants. Reject unsupported folds. Full event evaluation retains the contiguous pre/post context.

## Experiments and units

A uses the original CNN detector. B adds the prior room profile. C uses interference filtering without a profile. D combines profile, processing, raw evidence and temporal confirmation. Replay the same held-out clips with the latest prior independently vacant matching setup. Never use activity truth to adapt. Verify baseline end precedes task start manually. Include baseline acquisition cost and rejection rate.

E compares D only on matched hybrid WE1 trials. Require complete ordered boot, sequence and microsecond grid, no fault reports and stable lost counter. Report missing coverage. Require identical preprocessing and checkpoint for a separate parity claim. Model 901 has different weights and policy from a retrained host, so this comparison is descriptive. Audit counters at boundaries and sample state, label and confidence discrepancies. Partial reports can contribute telemetry statistics only.

trials.csv lists binary outcomes. failures.csv selects misses and unmatched alarms. Match first confirmation from onset through +10 s. Other alarms count towards unmatched alarms per valid monitored hour. Negative trials with alarms are FP. Positive trials without matches are FN. Report sensitivity TP/(TP+FN), specificity TN/(TN+FP), complements FNR/FPR, precision TP/(TP+FP), harmonic F1 and correct fraction. Undefined ratios are null. Report onset-to-confirmation milliseconds, denominators and exclusions. Wilson 95% sensitivity bounds assume independent trials. For repeated people and rooms, resample independent room groups with replacement preserving participant blocks and paired arms, report percentile bounds only with adequate independent groups. Do not infer population reliability from windows.

metrics.json and accuracy.svg use observed inputs only. Inspect failures by condition, room, timing faults, placement and calibration. Archive raw logs, trial roster, exact commands, locks, code hashes, drift and reviewer disposition. Separate sequence gap fraction from RF loss requiring TX reference counts. Report median WE1 compute time and minimum observed free heap separately from measured task stack margins and peak allocations. Use an approved calibrated logging meter per rail, integrate V×I over timestamps for energy, normalize by elapsed time for mean power, include uncertainty, sampling and modem state. No meter means unavailable.
