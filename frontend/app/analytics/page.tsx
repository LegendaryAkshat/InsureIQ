"use client";
import { useState } from "react";
import { Title, DownloadReport } from "@/components/common";
import { Charges, Bars } from "@/components/chart";
import training from "../../../docs/training.json";
import report from "../../../docs/evaluation.json";
import { percent, usd } from "@/lib/api";
export default function Analytics() {
  const [without, set] = useState(false);
  const metrics = report.metrics[without ? "without_sex" : "primary"];
  return (
    <>
      <Title
        title="Dataset analytics"
        description="Explore the US training sample and inspect held-out errors across groups."
      >
        <DownloadReport
          name="analytics"
          data={{
            training,
            metrics,
            importance: report.explanations.mean_absolute_usd,
          }}
        />
      </Title>
      <div className="columns">
        <div className="grid gap-5 content-start">
          <Charges full />
          <section className="card">
            <h2>Reading the data</h2>
            <p className="mt-2">
              The sample contains 1,337 distinct records. Training used 935,
              calibration used 201 and testing used 201. Groups with fewer than
              five training records are hidden from the charge chart.
            </p>
            <p className="mt-3">
              These historical US records lack diagnoses and longitudinal
              treatment history. The sample cannot establish causality or
              represent costs in other countries.
            </p>
          </section>
        </div>
        <section className="card">
          <h2>Global cost drivers</h2>
          <p className="sub">Mean absolute SHAP · 201 test records</p>
          <Bars values={report.explanations.mean_absolute_usd} />
          <small>
            Encoded categories are grouped. Interaction terms remain distinct.
          </small>
        </section>
      </div>
      <section className="card">
        <div className="row">
          <h2>Subgroup performance</h2>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={without}
              onChange={(e) => set(e.target.checked)}
            />
            Exclude recorded sex from model
          </label>
        </div>
        <p className="sub">
          Positive bias indicates overprediction. Small groups have greater
          uncertainty.
        </p>
        <div className="scroll mt-3" tabIndex={0}>
          <table>
            <thead>
              <tr>
                {[
                  "Group",
                  "Rows",
                  "MAE",
                  "RMSE",
                  "Bias",
                  "Coverage",
                  "Mean width",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(metrics).map(([name, m]) => (
                <tr key={name}>
                  <td>{name}</td>
                  <td>{m.n}</td>
                  <td>{usd(m.mae, 2)}</td>
                  <td>{usd(m.rmse, 2)}</td>
                  <td>{usd(m.bias, 2)}</td>
                  <td>{percent(m.coverage)}</td>
                  <td>{usd(m.width)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
