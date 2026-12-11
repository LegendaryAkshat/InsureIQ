# InsureIQ release results

Regenerate with `uv run --locked python -m deployment.results`. This summary reads the committed aggregate reports without refitting.

## Training and selection

Mean absolute error in USD across 5 folds on 935 training rows. Lower is better.

| Model | Original inputs | Expanded inputs |
|---|---:|---:|
| XGBoost | $2,544.82 | $2,535.15 |
| LightGBM | $2,666.69 | $2,685.12 |
| Random Forest | $2,833.72 | $2,833.59 |
| Ridge | $4,208.09 | $2,869.65 |
| Linear | $4,199.49 | $2,896.39 |
| Elastic Net | $4,522.70 | $3,300.94 |
| Dummy | $8,660.27 | $8,660.27 |

Optuna trial 26 had the lowest validation MAE of 30 trials at $2,514.48. The search reused the training folds. See the [benchmark](benchmark_report.md) and [selection record](selection.json).

## Frozen test results

Separate calibration used 201 rows for nominal 90% intervals. Coverage measures how often the observed charge fell inside the interval.

| Model | MAE | RMSE | R² | Covered | Mean width |
|---|---:|---:|---:|---:|---:|
| Primary | $2,629.69 | $4,691.12 | 0.8251 | 181/201 (90.05%) | $8,152.88 |
| Without recorded sex | $2,630.30 | $4,687.76 | 0.8254 | 181/201 (90.05%) | $8,106.22 |

The sensitivity comparison cannot establish fairness. Wide intervals limit individual use. See the [model card](model_card.md), [subgroups](subgroups.md) and [evaluation](evaluation.json).

## Provenance

- Model v1 evaluated at revision `cd6427814ab251eaa46a8e62f80d7da5c47fc999`
- Dataset SHA-256 `388eff679557d08ac19f463d025de5e0b4adc482537c8456d19934d78621fd47`
- Training SHA-256 `08df504c595a2cf8e6bab5cdc01a55c8923cdd7c7ee050f332951d825c23d339`
- Split seed 42
