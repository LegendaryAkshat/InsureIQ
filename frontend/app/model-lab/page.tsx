"use client";
import { cardPath } from "@/lib/api";
import { useState } from "react";
import { Database, Focus, ShieldCheck, Wallet } from "lucide-react";
import { Title, DownloadReport, Stats } from "@/components/common";
import benchmark from "../../../docs/benchmark.json";
import evaluation from "../../../docs/evaluation.json";
import { percent, usd } from "@/lib/api";
export default function Lab() {
  const [expanded, set] = useState(true);
  const scores = benchmark.scores[expanded ? "Expanded" : "Original"];
  const m = evaluation.metrics.primary.all;
  return (
    <>
      <Title
        title="Model Lab"
        description="Compare validation experiments and review the frozen XGBoost model."
      >
        <DownloadReport name="benchmark" data={{ benchmark, evaluation }} />
      </Title>
      <div className="sectionTitle">
        <h2>Held-out results · XGBoost v1</h2>
      </div>
      <Stats
        items={[
          ["R² score", m.r2.toFixed(4), "Target 0.85", <Focus key="r" />],
          [
            "Mean absolute error",
            usd(m.mae, 2),
            "Test sample",
            <Wallet key="m" />,
          ],
          [
            "Interval coverage",
            percent(m.coverage),
            "Target 90%",
            <ShieldCheck key="s" />,
          ],
          [
            "Test sample",
            String(m.n),
            "Independent records",
            <Database key="d" />,
          ],
        ]}
      />
      <section className="card">
        <div className="row">
          <h2>Five-fold validation</h2>
          <select
            aria-label="Feature set"
            value={expanded ? "Expanded" : "Original"}
            onChange={(e) => set(e.target.value === "Expanded")}
          >
            <option value="Expanded">Expanded features</option>
            <option value="Original">Original features</option>
          </select>
        </div>
        <p className="sub">
          Seven untuned candidates · 935 training records · sorted by lowest MAE
        </p>
        <div className="scroll mt-4" tabIndex={0}>
          <table>
            <thead>
              <tr>
                {[
                  "Regressor",
                  "MAE",
                  "RMSE",
                  "R²",
                  "Fit time",
                  "p50",
                  "p95",
                ].map((key) => (
                  <th key={key}>{key}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(scores)
                .sort((a, b) => a[1].mae - b[1].mae)
                .map(([name, s]) => (
                  <tr key={name}>
                    <td>
                      <strong>{name}</strong>
                    </td>
                    <td>
                      {usd(s.mae, 2)}
                      <div className="track">
                        <div
                          style={{
                            width: (s.mae / scores.Dummy.mae) * 100 + "%",
                          }}
                        />
                      </div>
                    </td>
                    <td>{usd(s.rmse, 2)}</td>
                    <td>{s.r2.toFixed(4)}</td>
                    <td>{s.fit_seconds.toFixed(3)} s</td>
                    <td>{s.p50_ms.toFixed(1)} ms</td>
                    <td>{s.p95_ms.toFixed(1)} ms</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
        <small className="mt-4">
          Fit time is the fold average. Latency includes preprocessing for 25
          warm single-row predictions per candidate.
        </small>
      </section>
      <section className="card mt-5">
        <h2>Model card · XGBoost v1</h2>
        <p className="mt-3">
          Trial 26 of 30 selected 275 depth-three trees on expanded features.
          Five-fold MAE reached $2,514.48. The frozen model scored below the
          0.85 R² target on independent testing.
        </p>
        <p className="mt-3">
          The 90% split conformal interval uses a $4,108.94 radius with a zero
          lower floor. Coverage is marginal and can vary across groups. Recorded
          female cases averaged $503.82 in underprediction and male cases
          averaged $354.47 in overprediction.
        </p>
        <p className="mt-3">
          Use for educational analysis only. Do not use for underwriting,
          eligibility, premium decisions or medical advice. No production
          approval has been granted.
        </p>
        <a href={cardPath} download className="textLink mt-4">
          Download full model card ↓
        </a>
      </section>
    </>
  );
}
