# Room setup and rollback

The five generated examples use bedroom, living_room, washroom, corridor and custom in that order. These names identify synthetic configurations. The generator models changes in gain only. No bathroom-specific mitigation is implemented.

Use a unique pseudonymous room ID and a separate Link for each transmitter, receiver and placement. Include the receiver device alias, link alias, source, channel, bandwidth and a setup alias for placement, gain mode and firmware revision. Use a new setup after equipment changes. capture checks available receiver metadata. The operator supplies transmitter identity and placement. Confirm the room is empty independently, keep radios still and record door state. Review an unexpected change before replacing the baseline.

Run from WiShield with the local Python environment and Phase 4 forest available. This example uses simulated input only.

```python
from pathlib import Path
from wishield.calibration.engine import Engine
from wishield.calibration.evaluate import rooms
from wishield.calibration.profile import Profile, Settings
from wishield.ml.run import restore

link, quiet, clips = next(rooms())
engine = Engine(link, Settings(seconds=4))
profile = engine.calibrate(quiet, vacant=True)
path = profile.save(Path("runs/example-profiles"))
predict = restore(Path("runs/phase4/forest.json"))
result = engine.process(clips[5], predict)
print(result["state"], result["review"], result["raw"])
engine.restore(Profile.load(path, link))
```

For authorized recordings, use engine module capture(stream, link, session, participant) on contiguous validated Packets at 50 Hz. The default activity label is unknown. Supply independently verified flags to process. Never assume vacancy from predicted emptiness. Reject corrupted, clipped or discontinuous input. Do not interpolate gaps. Check reception and metadata before retrying.

Save snapshots explicitly. Exclusive creation prevents overwrites. Keep the highest version when rolling back in memory. After restart load the latest first, then the reviewed earlier version to retain the version ceiling. Restoration resets the drift anchor and latch. Recheck vacancy and comparability before use. The checksum detects accidental corruption only. Store real profiles outside synced folders on access-controlled encrypted storage after approval. No hardware collection has been authorized.
