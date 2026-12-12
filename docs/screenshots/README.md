# InsureIQ walkthrough

These Chrome captures show the [public demo](https://legendaryakshat.github.io/InsureIQ-Demo/) using hypothetical profiles evaluated in the browser. To refresh the gallery, follow the [static export steps](../phase-7.md) and run `node check-demo.mjs --screenshots` from frontend. Run without the flag for the 390-pixel mobile checks.

## Overview

Read the held-out metrics alongside the training data and model contributions.

![Overview with performance metrics and charts](demo-overview.png)

## Predict

The default profile returns $6,094.46. The nominal 90% interval extends from $1,985.52 to $10,203.39. The bars show signed contributions relative to the model baseline.

![Synthetic example with uncertainty and signed contributions](demo-predict.png)

## Compare

The default scenarios differ only in age. The $3,748.73 difference describes the fitted model's response to those inputs. It cannot predict an individual's spending trajectory.

![Two hypothetical scenarios with ages 35 and 45](demo-compare.png)

## Analytics

Explore training summaries and examine held-out errors by subgroup. Check the number of observations before comparing groups.

![Training summaries and subgroup performance](demo-analytics.png)

## Model Lab

Switch between original and expanded inputs to examine cross-validation scores separately from the final test results.

![Benchmark comparison and model card](demo-model-lab.png)

## Monitoring

The static dashboard shows a simulated distribution shift. Live operational statistics require the local API.

![Synthetic distribution comparison](demo-monitoring.png)

## Assistant

Explore evidence from preset synthetic examples and the model evaluation.

![Assistant showing benchmark evidence](demo-assistant.png)

## Local dashboard

The API-backed dashboard accepts hypothetical profiles. See the [desktop overview](overview.png) and [mobile estimate](prediction-mobile.png).
