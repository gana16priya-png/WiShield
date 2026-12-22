# Bathroom monitoring architecture

[Methods](INTERFERENCE_MATHEMATICS.md) · [Evaluation](ROBUSTNESS_EVALUATION.md) · [Setup](BATHROOM_DEPLOYMENT_GUIDE.md)

The simulation adapter extends synthetic.packets with labeled overlays. A valid Phase 4 recording with Phase 5 link metadata feeds two separate detectors. The raw path retains original scores and decisions. The second uses a frozen calibration snapshot and one selected filter. No replay updates the baseline. Use independent vacancy confirmation and Phase 5 gates separately. Link types include bedroom, living_room, corridor, washroom and custom.

Mode defaults to adaptive filtering, confidence .55, impact 22, interference .45, quality .75, three repeats and two seconds timeout. The original detector retains Phase 4 defaults. Inspect events, review, recalibrate and both timelines even if the final state looks normal.

- normal_activity covers confident routine windows. High likelihood can give environmental_disturbance. Unknown predictions and some disagreements during transitions give uncertain_activity.
- suspected_fall follows a rapid raw excursion with sufficient fall score on either path or a pending detector.
- temporally_confirmed_potential_fall can follow either detector confirmation, three quiet tails after triggering, or three consecutive strong rapid windows increased to four under interference. These windows overlap. Trigger expiry is four seconds and duplicate cooldown is 15 seconds. Inactivity is optional.
- monitoring_degraded indicates invalid, weak, stale or unstable data. Intact weak signals retain evidence with degraded flags. Corrupt input can invalidate the entire clip. A whole-clip median shift beyond the Phase 5 drift setting requests recalibration. Motion can trigger this too.

Recording boundaries reset temporal state. This is offline review only. Never discard raw evidence because a filter disagrees.
