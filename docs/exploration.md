# Training data exploration

Source SHA-256 `388eff679557d08ac19f463d025de5e0b4adc482537c8456d19934d78621fd47`

Training SHA-256 `08df504c595a2cf8e6bab5cdc01a55c8923cdd7c7ee050f332951d825c23d339`

Across 935 records, mean charges were $13,479.91 and median charges were $9,541.70. The middle half ran from $4,567.80 to $17,006.68. Sample skewness was 1.48.

The 1.5 × IQR rule flagged 97 records outside $-14,090.51 to $35,664.98. All were retained.

![Training distributions, grouped medians and correlations](training.png)

## Completeness after validation

|Field|Missing|
|---|---:|
|age|0|
|sex|0|
|bmi|0|
|children|0|
|smoker|0|
|region|0|
|charges|0|

## Representation and charges

|Group|Value|Rows|Share|Median USD|Mean USD|
|---|---|---:|---:|---:|---:|
|smoker|no|744|79.6%|7,351.95|8,422.77|
|smoker|yes|191|20.4%|36,021.01|33,178.90|
|region|northeast|220|23.5%|10,302.43|13,908.88|
|region|northwest|230|24.6%|8,780.22|12,117.44|
|region|southeast|260|27.8%|9,518.60|15,163.92|
|region|southwest|225|24.1%|8,825.09|12,507.24|
|sex|female|467|49.9%|9,541.70|12,545.59|
|sex|male|468|50.1%|9,525.34|14,412.23|
|children|0|406|43.4%|9,583.81|12,297.12|
|children|1|238|25.5%|8,554.13|12,677.66|
|children|2|154|16.5%|9,421.97|16,123.36|
|children|3|105|11.2%|11,488.32|16,237.13|
|children|4|19|2.0%|11,033.66|14,513.41|
|children|5|13|1.4%|9,222.40|10,011.20|

Group differences describe associations in this sample. They cannot establish causes or predict savings. Numeric correlations are Pearson coefficients. Shading spans the middle 50% within each bin. Age and BMI charts omit bins with fewer than five records.
