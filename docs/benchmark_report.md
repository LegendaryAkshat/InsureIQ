# Five-fold benchmark

Training rows only · 935 observations · shuffled KFold seed 42

Training SHA-256 `08df504c595a2cf8e6bab5cdc01a55c8923cdd7c7ee050f332951d825c23d339`

Each fold fits its own preprocessing pipeline. Scores and fit times are fold means. SD is the sample standard deviation of fold MAE. Latency includes preprocessing for 25 warm single-row calls per configuration on the local machine. Timing varies with system load.

|Inputs|Model|MAE USD|SD USD|RMSE USD|R²|Fit s|p50 ms|p95 ms|
|---|---|---:|---:|---:|---:|---:|---:|---:|
|Original|XGBoost|2,544.82|163.56|4,573.72|0.8636|1.011|31.48|45.32|
|Original|LightGBM|2,666.69|103.57|4,748.26|0.8531|0.143|21.88|28.95|
|Original|Random Forest|2,833.72|185.90|4,989.04|0.8383|1.155|51.56|88.56|
|Original|Linear|4,199.49|336.33|6,117.02|0.7559|0.036|17.21|27.20|
|Original|Ridge|4,208.09|335.30|6,117.06|0.7559|0.047|19.85|27.45|
|Original|Elastic Net|4,522.70|293.35|6,264.67|0.7447|0.046|20.55|29.64|
|Original|Dummy|8,660.27|668.94|13,089.30|-0.1049|0.032|14.99|18.75|
|Expanded|XGBoost|2,535.15|144.81|4,572.61|0.8637|1.283|62.98|125.70|
|Expanded|LightGBM|2,685.12|160.18|4,762.84|0.8524|0.259|45.64|61.01|
|Expanded|Random Forest|2,833.59|123.41|4,964.69|0.8400|1.820|49.60|73.42|
|Expanded|Ridge|2,869.65|251.56|4,809.93|0.8493|0.079|42.91|58.63|
|Expanded|Linear|2,896.39|234.56|4,817.15|0.8489|0.078|50.39|72.11|
|Expanded|Elastic Net|3,300.94|277.66|5,145.81|0.8272|0.081|42.86|65.12|
|Expanded|Dummy|8,660.27|668.94|13,089.30|-0.1049|0.062|36.93|46.37|

## Feature ablation with XGBoost

For the lowest-MAE expanded model, remove one engineered feature at a time. Positive changes mean removal increased error. Correlated features can mask each other. Small differences may reflect fold variability.

|Removed input|MAE USD|Change USD|
|---|---:|---:|
|age_squared|2,535.15|+0.00|
|bmi_squared|2,535.15|+0.00|
|smoker_bmi_interaction|2,528.06|-7.09|
|smoker_age_interaction|2,543.28|+8.13|
|age_bmi_interaction|2,560.18|+25.03|
|has_dependents|2,535.15|+0.00|
|age_group|2,532.78|-2.38|
|bmi_group|2,534.29|-0.86|

These are exploratory validation scores. Selection on the same folds can make estimates optimistic. Calibration and test evaluation remain pending.
