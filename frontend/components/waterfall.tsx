import { useState } from "react";
import type { Explanation } from "./profiles";
import { usd } from "@/lib/api";
import { signed, waterfall } from "@/lib/waterfall";
export function Waterfall({ result }: { result: Explanation }) {
  const [all, expand] = useState(false);
  const { rows, position } = waterfall(result, all);
  return (
    <section className="card mt-6">
      <div className="row">
        <h2>What shaped this estimate?</h2>
        <button
          className="textLink"
          aria-expanded={all}
          onClick={() => expand(!all)}
        >
          {all ? "Show top five" : "Show all contributions"}
        </button>
      </div>
      <p className="sub">
        SHAP waterfall · Start at the model baseline. Teal adds to the running
        estimate and purple subtracts. Open a row to inspect the amounts.
      </p>
      <strong className="block my-4">
        Model baseline {usd(result.baseline, 2)}
      </strong>
      {rows.map(({ name, value, from, to }) => (
        <details key={name} className="waterStep">
          <summary>
            <span>{name}</span>
            <span aria-hidden="true" className="waterTrack">
              <i
                style={{
                  left: position(Math.min(from, to)) * 100 + "%",
                  width: Math.abs(position(to) - position(from)) * 100 + "%",
                  background: value >= 0 ? "var(--accent)" : "#9974e6",
                }}
              />
              <b style={{ left: position(to) * 100 + "%" }} />
            </span>
            <strong className="text-right">{signed(value)}</strong>
          </summary>
          <p className="sub">
            Running estimate {usd(from, 2)} → {usd(to, 2)}
          </p>
        </details>
      ))}
      <p className="mt-4">
        <strong>
          Final estimate {usd(result.prediction.estimated_charges, 2)}
        </strong>{" "}
        · Values are rounded independently to cents.
      </p>
    </section>
  );
}
