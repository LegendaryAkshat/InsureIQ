import type { Explanation } from "@/components/profiles";
import { usd } from "./api";
export function signed(value: number) {
  return (
    (value >= 0.005 ? "+" : "") + usd(Math.abs(value) < 0.005 ? 0 : value, 2)
  );
}
export function waterfall(result: Explanation, all = false) {
  const terms = Object.entries(result.contributions).sort(
    (a, b) => Math.abs(b[1]) - Math.abs(a[1]),
  );
  if (!all && terms.length > 5) {
    const rest = terms.splice(5);
    terms.push([
      "Other " + rest.length + " terms",
      rest.reduce((sum, [, v]) => sum + v, 0),
    ]);
  }
  let total = result.baseline;
  const step = ([key, value]: [string, number]) => {
    const from = total;
    total += value;
    const name = key
      .replace(/_interaction$/, "")
      .replaceAll("_", " ")
      .replace(/bmi/g, "BMI")
      .replace(/smoker (age|BMI)/, "Smoking × $1")
      .replace("age BMI", "Age × BMI")
      .replace(/^./, (c) => c.toUpperCase());
    return { name, value, from, to: total };
  };
  const rows = terms.map(step);
  const target = result.prediction.estimated_charges;
  if (Math.round(total * 100) !== Math.round(target * 100))
    rows.push(
      step([
        target === 0 && total < 0 ? "Zero floor" : "Model rounding",
        target - total,
      ]),
    );
  const points = [result.baseline, ...rows.map((r) => r.to)];
  const low = Math.min(...points),
    span = Math.max(...points) - low || 1;
  return { rows, position: (n: number) => (n - low) / span };
}
