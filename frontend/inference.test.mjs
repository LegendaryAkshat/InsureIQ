import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { explain } from "./lib/inference.mjs";

const load = (name) =>
  JSON.parse(readFileSync(new URL("./lib/" + name + ".json", import.meta.url)));
const model = load("browser-model");
const examples = load("examples");

test("browser estimates, intervals and attributions agree with the pinned API examples", () => {
  for (const { profile, result } of examples) {
    const actual = explain(model, profile);
    assert.deepEqual(actual.prediction, result.prediction);
    assert.ok(Math.abs(actual.baseline - result.baseline) < 0.05);
    for (const [feature, amount] of Object.entries(result.contributions)) {
      assert.ok(
        Math.abs(actual.contributions[feature] - amount) < 0.05,
        feature,
      );
    }
  }
});

test("reject invalid or missing inputs before tree evaluation", () => {
  for (const invalid of [
    { age: 64.5 },
    { children: -1 },
    { bmi: NaN },
    { bmi: 53.14 },
    { region: "" },
    { sex: undefined },
    { smoker: "maybe" },
  ])
    assert.throws(
      () => explain(model, { ...examples[0].profile, ...invalid }),
      RangeError,
    );
});
