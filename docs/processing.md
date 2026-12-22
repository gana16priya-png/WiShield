# Offline CSI processing

This path runs solely on software fixtures. See the [simulation contract](synthetic-csi.md) and [gallery](synthetic-gallery.html). From the repository root, use the existing virtual environment.

```python
from wishield.acquisition.synthetic import packets
from wishield.signal_processing.pipeline import analyze, Config
from wishield.signal_processing.spectral import fft

cfg = Config(radius=3, threshold=3, width=5, size=64, hop=16)
stream = packets(count=320, bins=16, rate_hz=64, seed=7, activity="walking")
result = analyze(stream, cfg)
print(result.statistics[0][0])  # bin position 0, first full window
print(fft(result.amplitude[0][:64], result.packet.rate_hz))
print(result.spectrogram(0, cfg)[0])  # carrier ID 0, first center time and spectrum
```

## Input boundary

Any iterable yielding immutable Packet objects satisfies PacketSource. Pass packets(...) for generated data or replay(lines) for synthetic JSON Lines. Replay fails at the first malformed line with a one-based line number. Future device adapters must independently map verified sample ordering and invalid flags. Never pass hardware records through the synthetic decoder.

Packet holds source (simulated or hardware), device and link aliases, nonnegative sequence and monotonic timestamp_us, positive integer rate_hz up to 1 MHz, optional activity (required for simulated input), 1 to 1024 unique integer subcarrier IDs and equally many finite complex samples. Optional fields include rssi_dbm (sanity range -200 to 0), positive channel and bandwidth_mhz and integer agc_gain and fft_gain. No identifying MAC is required. Synthetic IDs are positional. A hardware adapter may supply signed carrier IDs.

Analyze one finite, homogeneous segment. The first packet supplies metadata and carrier order. Duplicate or skipped sequences, empty input, nonmonotonic times, changing identities, rate, label, bandwidth, channel or carrier map cause errors. Elapsed time must be within strictly less than 1 microsecond of the ideal relative grid, allowing integer timestamp quantization. Treat gaps as faults and split segments. Real jitter handling and resampling require bench validation. No silent interpolation or zero filling.

## Operations and defaults

All time-domain arrays use carrier position first, then sample position. No bin averaging is performed. Durations are in samples unless otherwise specified.

1. **Polar conversion.** For H = I + jQ, amplitude is sqrt(I^2 + Q^2) and wrapped phase is atan2(Q,I) radians. Phase is undefined at zero magnitude and stored as None. Phase is available for inspection only. Hardware phase calibration remains open.
2. **Hampel filter.** For radius 3, take a centered neighborhood of up to seven amplitudes with median m. MAD is the median of |x - m|. Replace a point by m when |x - m| exceeds threshold (3) times 1.4826 times MAD. With zero MAD any nonmedian deviation is replaced. Edges use available neighbors. Inspect the raw trace alongside the result since genuine transients may be suppressed.
3. **Smoothing.** Take the centered arithmetic mean over width 5, clipped at the edges. Width must be positive and odd. Width 1 bypasses smoothing. Both centered filters use future values and require redesign or buffering for real-time operation.
4. **Normalization.** For each filtered carrier over the supplied segment, compute (x - mean) / population standard deviation. Constant signals map to zeros. Retain unscaled amplitudes. This offline transform sees the full segment. Never normalize across training and evaluation boundaries.
5. **Windows and features.** Start at zero, advance by hop 16 and retain full size 64 windows only. A short segment yields no statistics. Each entry pairs the start index with mean, median, population standard deviation, minimum, maximum, peak-to-peak range and RMS = sqrt(mean(x^2)). Compute on filtered amplitudes before scaling to preserve level differences.
6. **FFT.** The radix-2 transform uses X[k] = sum over n of w[n] x[n] exp(-j 2 pi k n/N). N must be a power of two >= 2. Default rectangular weights are 1. Report frequencies k Fs/N through Nyquist with magnitude |X[k]| / sum(w), doubled except at DC and Nyquist. This is amplitude, not power density.
7. **STFT.** For each complete window subtract its mean and use periodic Hann weights 0.5 - 0.5 cos(2 pi n/N). Report center time (start + (N-1)/2)/Fs seconds and one-sided FFT amplitudes. A short input raises an error. The gallery uses raw amplitude to retain interference, size 64 and hop 8 at 64 logical Hz. Frequency spacing is 1 Hz. The displayed dB scale is 20 log10(max(magnitude, 1e-6)) relative to one arbitrary unit.

## Visualization

```powershell
.\.venv\Scripts\python.exe -B -m wishield.visualize demo.html --seed 7
```

Choose a fresh filename. Existing files are protected. Open the local HTML file and select one of eight overview traces. Each links to raw and filtered bin 0 amplitudes, a raw amplitude heatmap and a bin 0 spectrogram. Fixed display ranges allow comparison and may clip extremes. No network requests, third-party plotting libraries or physical measurements are used. The full batch and charts live in memory. Use small fixtures for offline checks.
