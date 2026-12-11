# Medical Cost Personal Dataset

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
