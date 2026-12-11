# Data card for the Medical Cost Personal Dataset

InsureIQ uses the six profile fields below to estimate annual medical charges in USD. The target is charges. The source provides no reliable basis for inferring current premiums or future claims. The sampling frame, collection dates and independence of records remain unverified.

The [ingestion report](../docs/phase-1.md) records the input digest and duplicate audit. Of 1,338 rows, one exact duplicate was removed. Seed 42 allocated 935 rows to training, 201 to calibration and 201 to testing. The [release summary](../docs/results.md) ties the benchmark and evaluation to the same input and training digests.

Download the source separately and check its current terms before reuse. The project MIT license covers original code only. Keep row-level data and fitted bundles outside Git. Use synthetic profiles in the dashboard.

## Schema

[Source on Kaggle](https://www.kaggle.com/datasets/mirichoi0218/insurance). Place the extracted UTF-8 insurance.csv under raw/. Column order is flexible. All seven fields are required exactly once. Blank fields and additional columns fail validation.

| Field | Accepted domain |
|---|---|
| age | integer 18–64 |
| sex | female or male as recorded |
| bmi | finite 15.96–53.13 |
| children | integer 0–5 |
| smoker | yes or no |
| region | northeast, northwest, southeast or southwest |
| charges | finite nonnegative USD amount |

These bounds describe this dataset only. The small US sample has limited demographic coverage, potential bias and no longitudinal history, detailed diagnoses, treatment information or verified future pricing. It cannot represent Indian healthcare costs. There is no patient identifier to verify person-level independence.

Keep the first occurrence of each identical typed seven-field record. Retain expensive observations. A seeded, unstratified shuffle avoids using the target for allocation. Round each 15% holdout to the nearest row and assign the remainder to training. Small subgroups may be uneven. Use only training rows for exploratory modelling and feature selection.
