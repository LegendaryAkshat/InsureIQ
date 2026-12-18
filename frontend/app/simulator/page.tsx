"use client";
import { useMemo, useState } from "react";
import { PdfButton } from "@/components/pdf-button";
import { Waterfall } from "@/components/waterfall";
import { Title } from "@/components/common";
import { Button } from "@/components/ui/button";
import {
  numeric,
  choices,
  EstimateCard,
  type Explanation,
} from "@/components/profiles";
import model from "@/lib/browser-model.json";
import { explain } from "@/lib/inference.mjs";
import { usd } from "@/lib/api";

const initial = {
  age: 35,
  bmi: 27.5,
  children: 1,
  sex: "male",
  smoker: "no",
  region: "southwest",
};
export default function Simulator() {
  const [current, setCurrent] = useState(initial);
  const [reference, pin] = useState(initial);
  const result: Explanation = useMemo(() => explain(model, current), [current]);
  const original: number = useMemo(
    () => explain(model, reference).prediction.estimated_charges,
    [reference],
  );
  const delta =
    Math.round((result.prediction.estimated_charges - original) * 100) / 100;
  return (
    <>
      <Title
        title="What-if simulator"
        description="Explore hypothetical changes in annual medical charges. The browser runs the bundled model on your device."
      >
        <PdfButton result={result} reference={original} />
      </Title>
      <div className="pair">
        <section className="card">
          <h2>Adjust a scenario</h2>
          {numeric.map(([key, label, min, max]) => (
            <label key={key} className="block mt-4">
              <span className="row">
                {label}
                <strong>{current[key]}</strong>
              </span>
              <input
                aria-label={label}
                type="range"
                className="w-full"
                style={{ accentColor: "var(--accent)", padding: 0, height: 24 }}
                min={min}
                max={max}
                step={key === "bmi" ? 0.01 : 1}
                value={current[key]}
                onChange={(e) =>
                  setCurrent({ ...current, [key]: e.target.valueAsNumber })
                }
              />
            </label>
          ))}
          <div className="fields">
            {choices.map(([key, label, options]) => (
              <label key={key}>
                {label}
                <select
                  value={current[key]}
                  onChange={(e) =>
                    setCurrent({ ...current, [key]: e.target.value })
                  }
                >
                  {options.map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
            ))}
          </div>
        </section>
        <div className="min-w-0">
          <EstimateCard
            value={result.prediction}
            label="Current annual estimate"
          />
          <section className="card mt-4">
            <div className="row" aria-live="polite">
              <h2>Change from reference</h2>
              <strong data-testid="change" style={{ color: "var(--accent)" }}>
                {delta > 0 ? "+" : ""}
                {usd(delta, 2)}
              </strong>
            </div>
            <p className="sub">
              Reference {usd(original, 2)} · Age {reference.age} · BMI{" "}
              {reference.bmi} · {reference.children} dependents ·{" "}
              {reference.sex} · smoking {reference.smoker} · {reference.region}
            </p>
            <div className="actions">
              <Button onClick={() => pin(current)}>Set reference</Button>
              <Button variant="outline" onClick={() => setCurrent(reference)}>
                Restore reference
              </Button>
              <button
                className="textLink"
                onClick={() => {
                  pin(initial);
                  setCurrent(initial);
                }}
              >
                Reset both
              </button>
            </div>
          </section>
        </div>
      </div>
      <Waterfall result={result} />
      <p className="mt-5">
        Differences reflect model associations. They cannot establish cause or
        predict savings.
      </p>
    </>
  );
}
