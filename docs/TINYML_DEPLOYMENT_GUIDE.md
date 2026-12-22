# Reproduce the host export

From WiShield in PowerShell use the existing Phase 4 checkpoints, synthetic.jsonl and metrics.json. Conversion dependencies are isolated in .venv/edge. With an empty target and previously reviewed wheels, provision once using the command below. Do not install over an existing target.

    $py = '.\.venv\Scripts\python.exe'
    & $py -m pip install --no-index --find-links=.venv/edge-wheels --target .venv/edge -r wishield/edge/requirements.txt

Export regenerates model.h and synthetic metrics. Preserve earlier results in a separate versioned run before changing inputs. Model ID 901 is tied to this checkpoint, carrier order and normalization. Assign a new version in both producer and decoder before any model change.

    & $py -B -m wishield.edge.export
    $env:Path = 'C:\msys64\ucrt64\bin;' + $env:Path
    $edge = 'firmware/receiver/main'
    gcc -std=c11 -O2 -Wall -Wextra -Werror -shared "$edge/edge.c" -o runs/phase9/edge.dll
    gcc -std=c11 -O2 -Wall -Wextra -Werror -I $edge "$edge/edge.c" tests/edge_fixture.c -o runs/phase9/fixture.exe
    & $py -B -m wishield.edge.bench
    $env:WISHIELD_C_FIXTURE='.venv\wire_fixture.exe'
    & $py -B -m unittest discover
    npm.cmd --prefix frontend run check
    npm.cmd --prefix frontend run build
    npm.cmd --prefix frontend test

The isolated interpreter imports LiteRT and NumPy only for conversion and benchmark tests. Desktop DLL and fixture require Windows GCC and are never linked into the S3. Portable tests require generated artifacts. Check for skips on fresh machines. The two files metrics.json and portable.json feed AI models. Live monitoring and Devices show demo host model details. Dashboard simulator has no connected device feed. See [firmware build](FIRMWARE_BUILD_GUIDE.md) and [model report](MODEL_QUANTIZATION_REPORT.md).
