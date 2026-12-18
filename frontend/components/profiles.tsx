"use client";
import { useState } from "react";
import { ArrowRight, Calculator, RotateCcw } from "lucide-react";
import model from "@/lib/browser-model.json";
import { explain } from "@/lib/inference.mjs";
import { demo, api, usd } from "@/lib/api";
import { Button } from "./ui/button";
import { Title, Notice, DownloadReport } from "./common";
import { Bars } from "./chart";
type Estimate = {
  estimated_charges: number;
  model: { name: string; version: string };
  prediction_interval: {
    lower: number;
    upper: number;
    nominal_coverage: number;
  };
  warnings: string[];
  disclaimer: string;
  inference_time_ms?: number;
};
export type Explanation = {
  prediction: Estimate;
  baseline: number;
  contributions: Record<string, number>;
  interpretation: string;
};
type Comparison = { a: Estimate; b: Estimate; difference_usd: number };
export const numeric = [
  ["age", "Age (years)", 18, 64, 35],
  ["bmi", "BMI", 15.96, 53.13, 27.5],
  ["children", "Dependents", 0, 5, 1],
] as const;
export const choices = [
  ["sex", "Recorded sex", ["male", "female"]],
  ["smoker", "Smoking status", ["no", "yes"]],
  ["region", "US region", ["southwest", "southeast", "northwest", "northeast"]],
] as const;
function Fields({ id, title }: { id: string; title: string }) {
  return (
    <fieldset className="card">
      <legend className="sr-only">{title}</legend>
      <h2>{title}</h2>
      <div className="fields">
        {numeric.map(([key, label, min, max, value]) => (
          <label key={key}>
            {label}
            <input
              name={id + key}
              type="number"
              min={min}
              max={max}
              required
              step={key === "bmi" ? "any" : 1}
              defaultValue={key === "age" && id === "b" ? 45 : value}
            />
            <small>
              {min} – {max}
            </small>
          </label>
        ))}
        {choices.map(([key, label, options]) => (
          <label key={key}>
            {label}
            <select name={id + key}>
              {options.map((option) => (
                <option key={option} value={option}>
                  {option[0].toUpperCase() + option.slice(1)}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
export function EstimateCard({ value, label }: { value: Estimate; label: string }) {
  const { lower, upper, nominal_coverage } = value.prediction_interval;
  return (
    <section className="card estimate">
      <h2>{label}</h2>
      <div className="price">{usd(value.estimated_charges, 2)}</div>
      <p>{nominal_coverage * 100}% prediction interval</p>
      <div className="range" aria-hidden="true">
        <i
          style={{
            left:
              (100 * (value.estimated_charges - lower)) / (upper - lower || 1) +
              "%",
          }}
        />
      </div>
      <div className="row">
        <span>
          <small>Lower bound</small>
          <strong>{usd(lower, 2)}</strong>
        </span>
        <span className="text-right">
          <small>Upper bound</small>
          <strong>{usd(upper, 2)}</strong>
        </span>
      </div>
      <p className="sub">
        {value.model.name} · {value.model.version} ·{" "}
        {demo
          ? "Calculated in your browser"
          : value.inference_time_ms?.toFixed(1) + " ms"}
      </p>
      {value.warnings.map((w) => (
        <p key={w}>{w}</p>
      ))}
    </section>
  );
}
export default function Profiles({ compare = false }: { compare?: boolean }) {
  const [result, set] = useState<Explanation | Comparison>();
  const [pending, busy] = useState(false);
  const [error, fail] = useState("");
  const [all, expand] = useState(false);
  function reset() {
    set(undefined);
    fail("");
    expand(false);
  }
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    function read(id: string) {
      return Object.fromEntries([
        ...numeric.map(([key]) => [key, Number(data.get(id + key))]),
        ...choices.map(([key]) => [key, data.get(id + key)]),
      ]);
    }
    reset();
    busy(true);
    try {
      if (demo) {
        const first: Explanation = explain(model, read("a"));
        if (!compare) {
          set(first);
          return;
        }
        const a = first.prediction;
        const b = explain(model, read("b")).prediction;
        const cents = (value: Estimate) =>
          Math.round(value.estimated_charges * 100);
        set({ a, b, difference_usd: (cents(b) - cents(a)) / 100 });
        return;
      }
      set(
        compare
          ? await api<Comparison>("/api/v1/compare", {
              profile_a: read("a"),
              profile_b: read("b"),
            })
          : await api<Explanation>("/api/v1/explain", read("a")),
      );
    } catch (e) {
      fail((e as Error).message);
    } finally {
      busy(false);
    }
  }
  const single = result && "prediction" in result ? result : undefined;
  return (
    <>
      <Title
        title={compare ? "Compare scenarios" : "Predict medical charges"}
        description={
          demo
            ? "Enter hypothetical values. Your browser calculates the estimate locally and keeps your inputs on this device."
            : compare
              ? "Change a hypothetical profile to see how estimated annual charges differ."
              : "Use a hypothetical profile to estimate annual medical charges in USD."
        }
      >
        {result && (
          <DownloadReport
            name={compare ? "comparison" : "prediction"}
            data={demo ? { inference: "browser", ...result } : result}
          />
        )}
      </Title>
      <form
        onSubmit={submit}
        onChange={reset}
        onReset={reset}
        autoComplete="off"
      >
        <fieldset
          disabled={pending}
          className={compare ? "min-w-0" : "min-w-0 singleForm"}
        >
          <div className="pair">
            <Fields id="a" title={compare ? "Scenario A" : "Profile details"} />
            {compare ? (
              <Fields id="b" title="Scenario B" />
            ) : single ? (
              <EstimateCard
                value={single.prediction}
                label="Estimated annual charges"
              />
            ) : (
              <div className="card empty" aria-live="polite">
                <Calculator size={34} />
                <h2>{pending ? "Calculating estimate…" : "Your estimate"}</h2>
                <p>
                  {pending
                    ? "Running XGBoost and TreeSHAP."
                    : "Submit the profile to see an estimate, prediction interval and individual cost drivers."}
                </p>
              </div>
            )}
          </div>
          <div className="actions">
            <Button type="submit">
              {pending
                ? "Calculating…"
                : compare
                  ? "Compare scenarios"
                  : "Calculate estimate"}
              <ArrowRight size={17} />
            </Button>
            <Button type="reset" variant="outline">
              <RotateCcw size={15} />
              Reset
            </Button>
          </div>
        </fieldset>
      </form>
      {error && <Notice error={error} />}
      <div aria-live="polite">
        {result && "difference_usd" in result && (
          <>
            <div className="sectionTitle">
              <h2>Annual charges</h2>
              <strong>
                {" "}
                B − A · {result.difference_usd > 0 ? "+" : ""}
                {usd(result.difference_usd, 2)}
              </strong>
            </div>
            <div className="pair">
              <EstimateCard value={result.a} label="Scenario A" />
              <EstimateCard value={result.b} label="Scenario B" />
            </div>
          </>
        )}
        {single && (
          <section className="card mt-6">
            <div className="row">
              <h2>What shaped this estimate?</h2>
              <strong>Baseline {usd(single.baseline, 2)}</strong>
            </div>
            <p className="sub">
              {single.interpretation} Teal increases the estimate and purple
              decreases it.
            </p>
            <Bars
              signed
              values={Object.fromEntries(
                Object.entries(single.contributions)
                  .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
                  .slice(0, all ? undefined : 5),
              )}
            />
            <button className="textLink" onClick={() => expand(!all)}>
              {all ? "Show top five" : "Show all contributions"}
            </button>
          </section>
        )}
        {result && (
          <p className="mt-5">
            Intervals describe expected coverage across similar cases.
            Individual charges may fall outside these bounds. Scenario
            differences do not establish savings.
          </p>
        )}
      </div>
    </>
  );
}
