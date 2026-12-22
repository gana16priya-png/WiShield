# Synthetic CSI v1

Run `python -m wishield.acquisition.synthetic` from the repository root. Output is streaming JSON Lines on stdout. Invalid CLI arguments produce diagnostics on stderr and exit code 2. The generator opens no serial ports and writes no files itself.

| Option | Default | Meaning |
|---|---|---|
| --count | 5 | Positive frame count |
| --bins | 32 | 1 to 1024 synthetic complex bins per frame |
| --rate-hz | 100 | 1 to 1000000 logical frames/s. No wall-clock pacing |
| --activity | baseline | Scenario identifier below |
| --seed | 0 | Integer for a private pseudorandom generator |

Every row carries schema `wishield.synthetic.v1`, source `simulated`, link_id `synthetic-01`, seed, rate_hz and zero-based sequence. timestamp_us is floor(sequence * 1000000 / rate_hz). It is relative to the simulated run.

Each iq array contains bin_count signed [I,Q] integer pairs. sample_layout is signed_i8_iq_pairs. length_bytes counts the equivalent two signed bytes per pair, excluding JSON framing. valid describes fixture construction only. Channel, bandwidth_mhz, rssi_dbm, agc_gain and fft_gain are null because no radio is involved.

New records include activity, device_id and positional subcarriers. Legacy rows default to baseline, fixture and consecutive indices. The baseline retains the original wobble. Each scenario uses seeded initial phases, a carrier-dependent amplitude response and bounded integer noise. Except for empty_room, a phase wobble and envelope-dependent phase term are applied.

| Scenario | Artificial stimulus |
|---|---|
| empty_room | Fixed phasors with quantization and small noise |
| standing | Small 0.4 Hz drift |
| walking | Combined 1.75 and 3.5 Hz oscillations |
| sitting | Midpoint tanh transition |
| lying_down | Slower, larger tanh transition |
| fall_like | Midpoint Gaussian pulse and abrupt tanh step |
| running_water | 11 Hz ripple with uniform jitter |
| environmental_noise | Independent uniform amplitude shifts over time |

Use e.g. `--activity fall_like --count 320 --rate-hz 64 --bins 16`. Frequencies and shapes are arbitrary engineering inputs. Low rates can alias stimuli. These names describe software fixtures only. Repeat the same arguments with the same interpreter and code for replay. This toy signal has no calibrated propagation model, actual subcarrier mapping or observed human behavior labels. Keep it separate from real captures and validate the board layout independently.
