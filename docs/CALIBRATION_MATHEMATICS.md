# Calibration mathematics

All constants are software defaults in Settings, chosen for simulated amplitude units. No physical thresholds have been established.

For each of bins 2 through 5 use amplitude a = hypot(I,Q). Let b be the sample median, v the population variance and n = 1.4826 median(|a-b|). The MAD scale is robust to isolated spikes. The variance also captures bursts. With L = noise_limit = 5, reliability w = 1/(1+v/L²) if 0 < v ≤ L², n ≤ L and b > L. Otherwise w = 0. Require at least three reliable bins. Phase 4 rejects any completely flat carrier before this step.

The four transforms are unchanged amplitude, 64+(a-b), 64+2(a-b)/max(1,n), and 64+2w(a-b)/max(1,n). The reference amplitude and target noise of 64 and 2 preserve approximate synthetic input scale. The CNN still applies its own fixed scaling. Zero weight gives a constant 64. Raw inference retains all bins.

Let D = drift = 4. Consistency C = max(0,1-median over bins of absolute first-half versus second-half median differences / D). Quality equals (1-loss) times the average of mean w, C, reliable fraction and max(0,1-median(n)/L). The default minimum is 0.55. Calibration requires C ≥ 0.5 and at least seconds × 50 frames (default 4 seconds). Use optional packet_loss in [0,1] for external diagnostics. Internal gaps fail validation and give zero usable quality. Sequence span estimates missing fraction inside the clip only. Any known loss blocks updates. Hardware requires minimum observed RSSI ≥ min_rssi (default -85 dBm).

Peak is the maximum over time of the median absolute bin deviation from the reference center. Initial calibration rejects peak ≥ motion (10) relative to its own center. Monitoring uses the current center and a threshold min(motion, noise_multiplier × max(1, median baseline noise)), multiplier 3. Median absolute center displacement from the original anchor ≥ step (10) or ≥ D for persistence (3) successive measured batches latches a change. Updates also require every bin displacement below D and all bins reliable.

Blend each center, variance, MAD noise and weight as (1-alpha) old + alpha batch with alpha 0.1, after the safety gates. This smooths batch estimates without computing a pooled variance. The anchor stays fixed until explicit calibration or restore. A concentrated single-bin perturbation can evade median-based detection. Inspect individual weights and retain the raw path.
