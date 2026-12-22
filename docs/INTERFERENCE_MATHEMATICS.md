# Synthetic overlays and interference mathematics

Use 256 samples at 50 Hz. Add a radial amplitude perturbation to synthetic complex CSI and round I/Q. Let t be seconds, j the bin, U uniform on [-1,1] shared across carriers each frame and V independent per bin. Arbitrary software fixtures only.

| Effect in generator order | Perturbation |
|---|---|
| clean | Zero |
| tap | 5 sin(2π9t) + 4U |
| shower | 9U + 8V |
| door | +16 from 1.6 s until 3.4 s |
| fan | 6 sin(2π12t + 0.1j) |
| reflection | 9 cos(j + 3t), spatial proxy |
| drift | 2t |
| fluctuation | 12V |
| loss | Omit sequence numbers congruent to 7 modulo 31 |
| unstable | 3V, simulated -94 dBm and 9 ms jitter every fifth frame, otherwise -65 dBm |

Use mean magnitude over bins 2–5 with 64 frames and hop 16. Rapid motion is maximum absolute eight-sample change. Let d be mean absolute first difference, L full variance, S final 16-frame variance and P fraction of four 16-frame blocks with variance above 8.

Normalize squared non-DC one-sided amplitudes from the centered Hann FFT by their sum. Use zeros for zero energy. H is fraction at 8 Hz and above. E is Shannon entropy in bits divided by log2(32). C is mean pairwise Pearson correlation with flat pairs assigned zero.

Likelihood = min(1,d/4) × [0.35H + 0.20E + 0.15(1−|C|) + 0.15P + 0.15 min(1,S/(L+1))].

This heuristic has no probability calibration. Quality is the fraction of carriers with variance strictly between 0 and 600. Additional link checks flag reception and timing faults.

## Select one transform per completed window

- adaptive follows samples with gain 1 − 0.8 × likelihood, initialized from the first sample.
- haar computes pair means and half differences. Zero details below magnitude 4 and invert.
- pca uses 12 power iterations on centered spatial covariance then subtracts the leading projection. Coherent movement can disappear.
- weight scales deviations from 64 with Phase 5 reliability. D uses adaptive scaling first in this case to avoid double weighting.
- frequency zeros Fourier bins at or above 8 Hz in absolute frequency and inverts. Window edges can introduce artifacts.
- robust uses a five-point centered median shortened at boundaries.
