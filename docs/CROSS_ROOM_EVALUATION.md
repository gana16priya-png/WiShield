# Five synthetic room holdouts

Software experiment only. No participant observations, physical CSI, real fall sensitivity or device measurements. See the [offline plots](phase5-synthetic.html).

From WiShield run the following with an unused output directory. The existing Phase 4 forest checkpoint is required for the update guard.

```powershell
.\.venv\Scripts\python.exe -B -m wishield.calibration.evaluate --out runs/phase5-final
```

The experiment uses five virtual rooms i = 0 through 4. Multiply I and Q of bin index j = 0 through 3 by 1+(4(i-2)+j-1.5)/64. Each room has a separate 240-frame verified empty fixture seeded 500+i. Eight activity fixtures seeded 600+10i through 607+10i supply 96 frames each. Windows of 64 frames at hop 16 give three correlated windows per recording. Each fold trains a fresh 32-tree Phase 4 forest with seed 17 on 96 windows from four rooms and scores 24 from one unseen room. The fixed path uses the existing global amplitude convention without a room correction.

Calibration uses only dedicated vacancy inputs. Activity labels are reserved for training in other rooms and scoring in the held-out room. No tuning used held-out labels. prepare rejects shared participant aliases across rooms, repeated sessions, exact duplicate windows and incomplete room coverage. One link per room in this benchmark. Before extending to real data verify independent vacancy, chronological order, consent, provenance and disjoint updates separately. A new room supplies its own unlabeled-by-activity baseline, so this protocol requires room access.

The second pass substitutes profiles after a separate verified quiet batch per room (seed 800+i, extra shift 0.5). A frozen Phase 4 synthetic forest guards adaptation. Four updates passed, room 4 retained its first profile. No scored activity drives an update. Both passes score the same activity clips. This tests a small calibration perturbation, without simulating longitudinal occupancy.

| Profile | Method | Correct / 120 | Macro F1 | Fall-like FP | Fall-like FN |
|---|---|---:|---:|---:|---:|
| Initial | Fixed | 107 | .8916 | 0 | 2 |
| Initial | Room subtraction | 111 | .9250 | 0 | 0 |
| Initial | Adaptive MAD | 118 | .9833 | 0 | 1 |
| Initial | Weighted MAD | 113 | .9417 | 3 | 0 |
| After update attempt | Fixed | 107 | .8916 | 0 | 2 |
| After update attempt | Room subtraction | 111 | .9250 | 0 | 0 |
| After update attempt | Adaptive MAD | 118 | .9833 | 0 | 0 |
| After update attempt | Weighted MAD | 114 | .9510 | 0 | 0 |

Each row includes 15 positive and 105 negative synthetic windows. These are argmax classification errors before temporal confirmation. The five positive clips are too few for reliable event estimates. The gain perturbation favors methods that remove gain. No method is selected for deployment. The CNN was exercised in replay tests only. Local metrics.json and updated.json include per-fold confusion matrices. The plots show initial profiles and a separate imposed drift series. The initial metrics matched the first run byte for byte.
