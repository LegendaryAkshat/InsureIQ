# Phase 2 findings

XGBoost had the lowest mean absolute error in both seven-model comparisons. Its expanded configuration averaged $2,535.15 in absolute error, 39.63% below the original linear regression baseline of $4,199.49. Mean fold RMSE was $4,572.61 and mean fold R² was 0.8637.

## What the extra features changed

Adding all eight features reduced XGBoost MAE by $9.67 relative to its original six inputs. Fold MAE standard deviations were $144.81 expanded and $163.56 original. The small gap warrants further validation. The measured warm p95 rose from 45.32 ms to 125.70 ms. These are 25 local calls per configuration, with other checks running concurrently, so repeat timings under controlled load before setting a service target.

Removing the smoking × BMI term gave the lowest exploratory MAE of $2,528.06. Removing age × BMI increased error by $25.03. Neither observation establishes causality. The omission runs reused the same folds. Carry both original and expanded XGBoost into tuning, with the six-input version as the simpler reference. No model was promoted.

## Verification

- The [exploration report](exploration.md) covers 935 training records. The 97 observations flagged by the IQR rule were retained.
- The [benchmark report](benchmark_report.md) and [JSON](benchmark.json) cover 14 main configurations and eight omissions. All 22 reported MAEs were checked against the JSON.
- Python 3.12.5 on Windows ran 31 passing tests. Statement coverage was 255 of 259 statements (98%). Ruff and strict mypy passed with missing third-party typing information ignored for pandas and scikit-learn.
- The loader verified the training checksum. Synthetic tests exercise missing holdouts, tampering, feature calculations, unseen categories, fold statistics, repeatability and reporting.
- Calibration and test data remain untouched in Phase 2. The next gate covers tuning, frozen selection, uncertainty, subgroup evaluation and explanations. No held-out accuracy or deployment claims are available.
