import { readFileSync } from "node:fs";
import { resolve } from "node:path";

// A Linux refit can differ from the Windows release. Check against the
// independent evaluation saved before the API was started.
const dir = process.env.INSUREIQ_ARTIFACTS || "../artifacts/v1";
const read = (file: string) =>
  JSON.parse(readFileSync(resolve(dir, file), "utf8"));
const amount = read("explanations.json").synthetic_example.prediction;
const usd = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});
export const estimate = usd.format(amount);
export const lower = usd.format(
  Math.max(0, amount - read("calibration.json").radius_usd.primary),
);
