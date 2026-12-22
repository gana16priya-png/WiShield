# Synthetic evaluation data

[synthetic-v1.jsonl](synthetic-v1.jsonl) contains 160 generated clips, 20 virtual groups and eight labels. Every record carries simulated provenance. All identifiers and samples are synthetic. No participants, rooms or device measurements are represented. [Apache-2.0](../LICENSE) covers the original WiShield material. This fixture supports software verification only.

From the repository root in PowerShell, use a fresh output path to reproduce the records and run training.

    $py = '.\.venv\Scripts\python.exe'
    & $py -B -m wishield.ml.run fixtures regenerated.jsonl --seed 17
    & $py -B -m wishield.ml.run train --data datasets/synthetic-v1.jsonl --seed 17 --out runs/reproduction

Compare parsed records to ignore platform-specific line endings. See the [protocol](../docs/MODEL_EVALUATION.md) and [bundled models](../backend/demo/).

Only this reviewed fixture is allowlisted here. Keep any future physical data encrypted, access-controlled and outside Git and synchronized folders. Record consent, withdrawal and retention terms before any collection.
