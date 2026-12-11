# InsureIQ v1 model card

This offline XGBoost regression candidate estimates annual medical charges in USD for educational analysis of the [Medical Cost dataset](../data/README.md). It has no production approval. Do not use it for quotes, eligibility, underwriting, medical advice or future expenditure guarantees.

## Selection and evaluation

Seed 42 assigned 935 unique rows to training, 201 to calibration and 201 to testing. The [30-trial search](selection.json) used five shuffled training folds, including both Phase 2 references. Zero-based trial 26 selected 275 depth-three trees and all eight engineered features. Mean validation MAE fell from $2,535.15 for the expanded reference to $2,514.48. This modest difference may reflect selection noise. Commit cd64278 froze selection before holdout access.

|Held-out metric|Primary|Without recorded sex|
|---|---:|---:|
|MAE|$2,629.69|$2,630.30|
|RMSE|$4,691.12|$4,687.76|
|R²|0.8251|0.8254|
|Covered rows|181 / 201|181 / 201|
|Mean interval width|$8,152.88|$8,106.22|

The primary model missed the 0.85 R² development target. Both configurations used identical hyperparameters and separate calibration. The second model is a sensitivity analysis only. Do not select a replacement from these test scores. Future model comparisons need fresh independent evaluation data.

## Uncertainty and subgroup limitations

The primary radius was $4,108.94, the 182nd smallest absolute calibration residual. Subtract and add the radius to the prediction, flooring bounds at zero. Observed coverage was 90.05%. The 90% target is marginal under exchangeability. It does not guarantee individual or subgroup coverage.

The primary model underpredicted by $503.82 on average across 90 female records and overpredicted by $354.47 across 111 male records. Omitting sex left these differences largely intact. Coverage below BMI 18.5 was 75% on just four records. Small groups, missing clinical history, unverified person-level independence and geographic or temporal shifts limit interpretation. No fairness guarantee follows from the small overall MAE difference. See [all subgroup results](subgroups.md).

## Explanations

![Global SHAP, permutation importance and dependence](explanations.png)

Native TreeSHAP contributions sum encoded categories within each input and retain engineered terms separately. The largest mean absolute contribution was the smoking × BMI interaction. Maximum reconstruction error across 201 test predictions was $0.044 rounded upward. Permutation values use five training shuffles per raw input. The dependence chart omits groups below five rows. Correlation and engineered interactions complicate attribution. These results explain model behavior, not causation or expected savings.

For a synthetic age-35 male profile with BMI 27.5, one dependent, no smoking and southwest region, the model estimated $6,094.46 against a $13,474.92 baseline. The smoking × BMI term contributed −$3,651.87. Download the [complete signed breakdown and aggregate evaluation](evaluation.json) under explanations.synthetic_example.

## Release boundaries

The [release summary](results.md) records the training and dataset hashes. A Linux refit produced $6,181.21 for the same example as the original Windows estimate of $6,094.46. The cause remains unresolved. Use the reviewed bundle for release checks. The [public demo](https://legendaryakshat.github.io/InsureIQ-Demo/) contains fixed synthetic examples. Input drift alone cannot demonstrate a change in prediction accuracy. Require fresh labelled evaluation before replacing v1.

## Reproducibility and privacy

The [README](../README.md) describes local reconstruction. The repository contains aggregate results and a synthetic example. Treat the local trained model as sensitive. Checksums detect changes against trusted metadata but cannot authenticate an untrusted joblib file. Load only artifacts built locally from trusted code.

Phase 3 verification on Windows with Python 3.12 ran 43 passing tests. Statement coverage was 453/466 (97%). Ruff and strict mypy passed with import exceptions for missing pandas, scikit-learn and joblib typing information.
