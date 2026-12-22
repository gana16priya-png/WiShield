# Adaptive room calibration

Phase 5 is an offline host experiment. The engine processes one independent recording at a time. It expects the Phase 4 rate, timing and I/Q format plus explicit link metadata. Use [setup](ROOM_SETUP_GUIDE.md), [equations](CALIBRATION_MATHEMATICS.md) and [room comparison](CROSS_ROOM_EVALUATION.md) together.

## Decision path

1. Bind one Engine to a Link and Settings. The initial state is calibration_required. Explicitly confirm vacancy before starting a batch. calibrate enters calibrating synchronously and either installs a new calibration_valid snapshot or raises ValueError with poor_signal_quality. Failure preserves any previous snapshot. Vacancy cannot be certified from a quiet signal alone.
2. process runs Phase 4 infer unchanged and returns its raw timeline, then checks calibration. Missing profiles, malformed data and link mismatches require review. A valid recording can also produce a separate adaptive timeline with reliability weighting. Always inspect both and the review flag. Preserve pending, degraded and confirmed indications. Never use a calibrated negative to dismiss a raw event. No notification is sent.
3. A sudden excursion or drift requests recalibration_recommended. A return to normal clears a transient. A large median shift or repeated drift latches the request until explicit calibration or restoration. Weak RSSI, gaps and unstable carriers can yield poor_signal_quality. A high quality score can coexist with substantial shift. Use state and reason together.
4. A new snapshot requires explicit vacancy for the whole batch, stable reception, sufficient duration, no emergency, uncertainty or suspected fall, and every raw and adaptive window confidently empty and monitoring. Replayed session IDs in this engine cannot update twice. A prior snapshot remains immutable. The caller must carry emergency, suspected and uncertain flags across clips and inhibit manual calibration during those conditions.

A temporary change followed by recovery could accompany opening and closing a door. Persistent changes could accompany furniture movement or radio relocation. Slow changes may reflect gain or environmental drift. Motion can trigger the same rules. No cause classifier exists. Review known changes independently and change the setup ID after relocation.

## Boundaries

This is batch replay. The detector resets at recording boundaries. Keep an entire event and its aftermath together. Data corruption can prevent raw inference too. Treat unavailable evidence as a fault. Calibration does not solve timing faults, weak occupancy evidence or device gain changes. The quality score describes the latest batch. EMA statistics represent multiple accepted batches. Configuration and session history must be logged separately. No deployment or safety claim follows.
