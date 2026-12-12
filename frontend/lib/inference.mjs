// Float32 comparisons and running sums match the pinned XGBoost CPU predictor.
const f32 = Math.fround;
const regions = ["southwest", "southeast", "northwest", "northeast"];

function transform(model, profile) {
  const { age, bmi, children, sex, smoker, region } = profile;
  if (
    !Number.isInteger(age) ||
    age < 18 ||
    age > 64 ||
    !Number.isFinite(bmi) ||
    bmi < 15.96 ||
    bmi > 53.13 ||
    !Number.isInteger(children) ||
    children < 0 ||
    children > 5 ||
    !["male", "female"].includes(sex) ||
    !["yes", "no"].includes(smoker) ||
    !regions.includes(region)
  )
    throw new RangeError("Check the hypothetical profile values.");
  const numeric = {
    age,
    bmi,
    children,
    age_squared: age * age,
    bmi_squared: bmi * bmi,
    smoker_bmi_interaction: smoker === "yes" ? bmi : 0,
    smoker_age_interaction: smoker === "yes" ? age : 0,
    age_bmi_interaction: age * bmi,
    has_dependents: Number(children > 0),
  };
  const categories = {
    sex,
    smoker,
    region,
    age_group:
      age < 30 ? "under30" : age < 45 ? "30-44" : age < 60 ? "45-59" : "60plus",
    bmi_group:
      bmi < 18.5
        ? "under18.5"
        : bmi < 25
          ? "18.5-25"
          : bmi < 30
            ? "25-30"
            : "30plus",
  };
  const levels = new Set(
    Object.entries(categories).map(([key, value]) => key + "_" + value),
  );
  return model.features.map((name, i) => {
    const [kind, key] = name.split("__");
    return kind === "numeric"
      ? f32((numeric[key] - model.mean[i]) / model.scale[i])
      : Number(levels.has(key));
  });
}

// For a depth-three tree each leaf path has at most eight feature subsets.
// A known split follows the input. An unknown split uses training cover.
// Repeated splits on one feature enter the same coalition.
function treeExplanation(tree, values, credits) {
  const path = new Map();
  let baseline = 0;
  let prediction = 0;
  function visit(index, matched, weight) {
    const [feature, threshold, left, right, cover] = tree[index];
    if (left === -1) {
      const leaf = f32(threshold);
      if (matched) prediction = leaf;
      baseline += weight * leaf;
      const entries = [...path];
      for (const [target, [present, absent]] of entries) {
        const others = entries.filter(([key]) => key !== target);
        // Integrate the marginal contribution over all feature orderings.
        let factor = 0;
        for (let mask = 0; mask < 2 ** others.length; mask++) {
          let probability = 1;
          let count = 0;
          others.forEach(([, probabilities], i) => {
            const known = Boolean(mask & (1 << i));
            count += Number(known);
            probability *= probabilities[known ? 0 : 1];
          });
          const combinations = others.length === 2 && count === 1 ? 2 : 1;
          factor += probability / (entries.length * combinations);
        }
        credits[target] += leaf * (present - absent) * factor;
      }
      return;
    }
    const previous = path.get(feature);
    if (!previous && path.size >= 3) throw new Error("Unsupported tree depth");
    for (const child of [left, right]) {
      const follows = values[feature] < f32(threshold) === (child === left);
      const fraction = tree[child][4] / cover;
      path.set(feature, [
        Number(follows) * (previous?.[0] ?? 1),
        fraction * (previous?.[1] ?? 1),
      ]);
      visit(child, matched && follows, weight * fraction);
    }
    if (previous) path.set(feature, previous);
    else path.delete(feature);
  }
  visit(0, true, 1);
  return { prediction, baseline };
}

// Exact half cents use the same ties-to-even rule as Python.
function dollars(value) {
  if (value <= 0) return 0;
  const scaled = value * 100;
  const lower = Math.floor(scaled);
  return (
    (scaled - lower === 0.5 && lower % 2 === 0 ? lower : Math.round(scaled)) /
    100
  );
}

export function explain(model, profile) {
  const values = transform(model, profile);
  let amount = f32(model.base);
  let baseline = amount;
  const credits = values.map(() => 0);
  for (const tree of model.trees) {
    const output = treeExplanation(tree, values, credits);
    amount = f32(amount + output.prediction);
    baseline += output.baseline;
  }
  /** @type {Record<string, number>} */
  const contributions = {};
  model.features.forEach((name, i) => {
    const [kind, feature] = name.split("__");
    const key =
      kind === "categorical"
        ? feature.slice(0, feature.lastIndexOf("_"))
        : feature;
    contributions[key] = (contributions[key] ?? 0) + credits[i];
  });
  if (amount < 0) contributions.zero_floor = -amount;
  return {
    prediction: {
      estimated_charges: dollars(amount),
      currency: "USD",
      prediction_interval: {
        lower: dollars(amount - model.radius),
        upper: dollars(amount + model.radius),
        nominal_coverage: model.nominal,
      },
      model: { name: "XGBoost", version: model.version },
      warnings: amount < 0 ? ["Negative estimate clipped to zero"] : [],
      disclaimer:
        "Educational medical charge estimate only. Not an insurance quote or medical advice.",
    },
    baseline,
    contributions,
    interpretation:
      "Signed USD contributions describe how the model reached this estimate.",
  };
}
