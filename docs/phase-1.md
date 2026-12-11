# Phase 1 verification

On Windows with Python 3.12.5, the Kaggle CSV produced SHA-256 `388eff679557d08ac19f463d025de5e0b4adc482537c8456d19934d78621fd47`. The 1,338 valid rows included one repeated record. All 1,337 distinct records were retained. Observed charges ranged from $1,121.8739 to $63,770.42801.

| Seed 42 partition | Rows | Intended use |
|---|---:|---|
| Training | 935 | EDA, fitting and cross-validation |
| Calibration | 201 | Conformal residuals |
| Test | 201 | Frozen release evaluation |

Two runs of ml.prepare produced byte-identical files. The second run compared every partition and manifest with the first. No raw records or generated partitions were committed.

- ml/data_validation.py and tests/test_validation.py cover schema, missing values, types, ranges, categories, checksums and duplicate handling. All 20 initial cases passed.
- ml/prepare.py and tests/test_prepare.py add partition completeness, disjointness, seed control, small-input rejection, output verification, tamper detection and CLI checks.
- The combined suite passed 24 tests with 98 of 99 executable statements covered. Only the module entry point was outside pytest coverage. Ruff and strict mypy passed. The dependency lock passed offline verification.

The next gate is training-only exploration and seven-model benchmarking. No model performance has been measured.
