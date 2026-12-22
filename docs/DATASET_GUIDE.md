# WiShield recording contract v1

One JSON object per UTF-8 line describes a contiguous, independently labeled clip. A recording can contain several clips with the same session_id. Split at activity boundaries. Never assign a new identity to slices from one recording. A long event trace can use a scenario label for review only. Do not use that label as ground truth for every surrounding window.

| Field | Contract |
|---|---|
| schema | wishield.recording.v1 |
| source | simulated or hardware. No mixing within a run |
| session_id | Stable pseudonymous recording ID across all related clips |
| participant_id, room_id | Stable nonempty aliases. For empty rooms use a documented non-person grouping alias. No identifying data |
| rate_hz, carriers | 50 and [2,3,4,5] in order for this model version |
| label | empty_room, standing, walking, sitting, lying_down, fall_like, running_water or unknown |
| frames | At least 64 rows of [sequence, timestamp_us, [[I,Q],[I,Q],[I,Q],[I,Q]]]. Nonnegative integers for time and sequence. Finite signed-byte range for each component. |

## Synthetic example and import

From the repository root with the isolated interpreter, use new filenames. The evaluated synthetic dataset is already present under runs/phase4/synthetic.jsonl.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -B -m wishield.ml.run fixtures datasets/example.jsonl --seed 17
& $py -B -m wishield.ml.run train --data datasets/example.jsonl --out runs/from-file
& $py -B -m wishield.ml.run infer runs/from-file/forest.json --data datasets/example.jsonl
```

The generator reuses the Phase 3A scenarios and maps environmental_noise to an unknown proxy. Every one of the 160 clips has 96 packets. The same eight pattern families recur in every fold. Different seeds change phases and noise. Fixture IDs group generation runs and have no human or physical meaning.

For approved real data, use wishield.acquisition.session.replay_session to recover (segment, record) pairs. Split on each segment, independent annotations and any acquisition faults. Pass each contiguous Packet sequence to wishield.ml.data.recording with session, participant and room aliases and the independently established label. Write the resulting dictionaries as JSON Lines. The parser already converts WS1 imaginary-first bytes. Do not swap them again. Keep the original acquisition file and its clock metadata separately. The hardware path requires the matching input contract, not automatic conversion of arbitrary rates. Training requires --data plus --authorized-data for reviewed hardware datasets. That flag does not itself confer permission. Never store sensitive data or derived private results in this synced workspace. Use approved encrypted locations, consent, withdrawal and retention policies.

## Quality and leakage controls

Reject missing sequences, non-finite values, malformed samples, clipped byte endpoints, frozen carriers and clock drift above 4 ms from the clip's nominal grid. Do not interpolate or infer inactivity from lost packets. Invalid inference clips produce a degraded result. Use only clips with independently verified label coverage for training.

Before windowing, connect clips that share any session, participant or room ID, then shuffle complete components with the configured seed. Assign floor(20%) components each to test and validation (minimum one each), the rest to training. Reject fewer than three components, missing classes and exact duplicate amplitude windows across folds. Overlapping windows with the same origin cannot cross splits. Every fold needs all eight labels. A crossed room/participant study may create one connected component. In that case plan independent cohorts or a separately reviewed split design. Never relax isolation silently.

Preserve input order, IDs, seed and interpreter for reproduction. Only the training fold supplies learned parameters. Validation selects the CNN checkpoint. The test fold is for reporting. Never tune values after observing test outcomes and then describe the same test set as independent. Synthetic groups cannot establish participant or room independence on real deployments.
