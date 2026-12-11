"use client";
import { useState } from "react";
import { usd, percent } from "@/lib/api";
import experiment from "../../docs/drift.json";

export type Telemetry = {
  requests: number;
  p50_ms: number | null;
  p95_ms: number | null;
  block: number;
  summary: null | {
    profiles: number;
    mean_width: number;
    charge_counts: number[];
    inputs: Record<string, number[]>;
  };
  charge_cuts: number[];
  drift: Record<string, number>;
};
const features = {
  age: "Age",
  bmi: "BMI",
  children: "Dependents",
  smoker: "Smoking status",
  sex: "Recorded sex",
  region: "Region",
};
function labels(key: keyof typeof features) {
  if (key === "age" || key === "bmi" || key === "children") {
    const cuts = experiment.cuts[key];
    return [
      ...cuts.map((v, i) => (i ? cuts[i - 1] + " – <" + v : "<" + v)),
      cuts[cuts.length - 1] + "+",
    ];
  }
  return experiment.levels[key];
}
function Scores({ scores }: { scores: Record<string, number> }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>Feature</th>
            <th>PSI</th>
            <th>KS</th>
            <th>JS</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(features).map(([key, label]) => (
            <tr key={key}>
              <td>{label}</td>
              {["psi", "ks", "js"].map((metric) => (
                <td key={metric}>
                  {scores[key + "_" + metric]?.toFixed(4) ?? "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Worker({ value }: { value: Telemetry }) {
  const s = value.summary;
  return (
    <section className="card mb-5">
      <div className="row">
        <h2>Current API worker</h2>
        <small>Since startup · {value.requests} inference requests</small>
      </div>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 my-5">
        {[
          ["p50 latency", value.p50_ms == null ? "—" : value.p50_ms + " ms"],
          ["p95 latency", value.p95_ms == null ? "—" : value.p95_ms + " ms"],
          ["Profiles summarized", s?.profiles ?? "—"],
          ["Mean interval width", s ? usd(s.mean_width, 2) : "—"],
        ].map(([key, v]) => (
          <div key={key} className="border-l-2 border-teal-500 pl-3">
            <small>{key}</small>
            <strong className="text-xl">{v}</strong>
          </div>
        ))}
      </div>
      <small>
        Latency shows approximate histogram upper bounds. Distribution summaries
        update every {value.block} successful profiles.
      </small>
      {s && (
        <>
          <details className="mt-4">
            <summary>Estimated charge distribution</summary>
            <div className="bars">
              {s.charge_counts.map((n, i) => (
                <div key={i}>
                  <div className="row">
                    <span>
                      {i ? usd(value.charge_cuts[i - 1]) : "$0"}
                      {i === value.charge_cuts.length
                        ? "+"
                        : " – <" + usd(value.charge_cuts[i])}
                    </span>
                    <strong>
                      {n} · {percent(n / s.profiles)}
                    </strong>
                  </div>
                  <div className="track">
                    <div style={{ width: percent(n / s.profiles) }} />
                  </div>
                </div>
              ))}
            </div>
          </details>
          {Object.keys(value.drift).length > 0 && (
            <details className="mt-4">
              <summary>Observed input drift</summary>
              <Scores scores={value.drift} />
              <p className="sub">
                Compared with matching training histograms. Exact KS needs
                individual samples and is omitted here.
              </p>
            </details>
          )}
        </>
      )}
    </section>
  );
}
export function Simulation() {
  const [feature, select] = useState<keyof typeof features>("age");
  const reference = experiment.reference[feature];
  const shifted = experiment.shifted[feature];
  const max = Math.max(...reference, ...shifted);
  return (
    <section className="card mt-5">
      <div className="row">
        <h2>Synthetic drift experiment</h2>
        <select
          aria-label="Distribution feature"
          value={feature}
          onChange={(e) => select(e.target.value as keyof typeof features)}
        >
          {Object.entries(features).map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <p className="sub">
        Training snapshot · {experiment.rows} profiles. Add 10 years up to age
        64 and set every third smoking status to yes. This simulation does not
        measure live accuracy.
      </p>
      <div className="pair mt-5">
        <div>
          <div className="legend">
            <span className="text-teal-600">● Reference</span>
            <span className="text-violet-500">● Shifted</span>
          </div>
          {labels(feature).map((label, i) => (
            <div
              key={label}
              className="grid grid-cols-[78px_1fr_70px] items-center gap-2 text-xs my-3"
            >
              <span>{label}</span>
              <div>
                <div
                  className="h-1.5 rounded bg-teal-500"
                  style={{ width: (reference[i] * 100) / max + "%" }}
                />
                <div
                  className="mt-1 h-1.5 rounded bg-violet-500"
                  style={{ width: (shifted[i] * 100) / max + "%" }}
                />
              </div>
              <span className="text-right">
                {reference[i]} / {shifted[i]}
              </span>
            </div>
          ))}
        </div>
        <div className="min-w-0">
          <Scores scores={experiment.statistics} />
        </div>
      </div>
      <details>
        <summary>How to read the scores</summary>
        <p>
          Population stability index (PSI) compares numeric bins. The
          Kolmogorov–Smirnov statistic (KS) measures the largest gap between
          cumulative distributions. Jensen–Shannon divergence (JS) compares
          category shares in bits. Zero indicates no measured change. A dash
          means that metric was not computed.
        </p>
      </details>
    </section>
  );
}
