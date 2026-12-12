# Browser inference

[Predict](https://legendaryakshat.github.io/InsureIQ-Demo/predict/) and [Compare](https://legendaryakshat.github.io/InsureIQ-Demo/compare/) evaluate user-entered hypothetical profiles on the device. GitHub Pages serves the static JavaScript, including the model. The hosting setup requires no inference service or API key. The assistant uses its existing set of synthetic examples.

## What the browser receives

The [exporter](../deployment/browser.py) loads the reviewed v1 bundle through the API's digest checks. Its [public JSON](../frontend/lib/browser-model.json) includes feature names, standardization parameters, base score, split thresholds, child indices, leaf values, node cover and interval calibration. Anyone can download and inspect these model parameters. Keep the raw records and joblib bundle outside the site.

[JavaScript inference](../frontend/lib/inference.mjs) reconstructs the engineered inputs and one-hot levels, follows float32 splits and accumulates tree outputs in model order. The uncertainty interval uses the frozen calibration radius and a zero floor. For each leaf, the explanation evaluates all subsets of distinct features on the path, weighting unknown branches by training cover. The v1 trees have depth at most three. Encoded categories are grouped into the original feature for display.

## Verification

With Node.js, the locked Python environment and the reviewed local v1 bundle, run from the repository root.

```powershell
uv run --locked python -m deployment.browser
node --test frontend/inference.test.mjs
```

The exporter compared four reference profiles and 512 seeded synthetic profiles with Python, including boundary values and feature-band transitions. All 516 estimates and both interval endpoints matched to the cent. The maximum absolute difference across baseline and attribution values was $0.017918. These checks measure implementation agreement. The [held-out evaluation](results.md) measures predictive performance.

Chrome checks exercise all seven routes and flag API requests. The mobile test changes the default profile to age 51, BMI 29.85 and smoking status yes. The expected estimate is $27,008.04. It also checks reset, contribution expansion and a zero difference for equal profiles. See [Pages publishing steps](phase-7.md#refresh-pages).
