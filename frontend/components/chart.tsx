"use client";
import { useState } from "react";
import {
  Area,
  ComposedChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import training from "../../docs/training.json";
import { usd } from "@/lib/api";
const groups = {
  age: "Age",
  bmi: "BMI",
  children: "Dependents",
  region: "Region",
  sex: "Recorded sex",
  smoker: "Smoking status",
};
export function Charges({ full = false }: { full?: boolean }) {
  const [group, setGroup] = useState<keyof typeof groups>("age");
  const [visible, setVisible] = useState({ mean: true, median: true });
  return (
    <section className="card chart">
      <div className="row">
        <h2>Medical charges</h2>
        <select
          aria-label="Group charges by"
          value={group}
          onChange={(e) => setGroup(e.target.value as keyof typeof groups)}
        >
          {Object.entries(groups).map(([key, label]) => (
            <option key={key} value={key}>
              By {label.toLowerCase()}
            </option>
          ))}
        </select>
      </div>
      <div className="legend">
        {(["mean", "median"] as const).map((k) => (
          <button
            key={k}
            aria-pressed={visible[k]}
            onClick={() => {
              if (visible[k] && !visible[k === "mean" ? "median" : "mean"])
                return;
              setVisible({ ...visible, [k]: !visible[k] });
            }}
          >
            <i className={k} />
            {k === "mean" ? "Mean" : "Median"}
          </button>
        ))}
      </div>
      <div
        className="chartPlot"
        key={group}
        style={{ height: full ? 320 : 236 }}
      >
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <ComposedChart
            data={training[group]}
            margin={{ left: 0, right: 14, top: 8, bottom: 0 }}
          >
            <defs>
              {["mean", "median"].map((k, i) => (
                <linearGradient key={k} id={k} x1="0" x2="0" y1="0" y2="1">
                  <stop
                    offset="0%"
                    stopColor={i ? "#8270ed" : "#0aa990"}
                    stopOpacity=".22"
                  />
                  <stop
                    offset="100%"
                    stopColor={i ? "#8270ed" : "#0aa990"}
                    stopOpacity=".01"
                  />
                </linearGradient>
              ))}
            </defs>
            <CartesianGrid
              vertical={false}
              stroke="var(--line)"
              strokeDasharray="4 4"
            />
            <XAxis
              dataKey="label"
              tickLine={false}
              axisLine={false}
              minTickGap={20}
              tickMargin={9}
              tick={{ fill: "var(--muted)", fontSize: 11 }}
            />
            <YAxis
              width={49}
              tickLine={false}
              axisLine={false}
              tick={{ fill: "var(--muted)", fontSize: 11 }}
              tickFormatter={(v) => (v ? "$" + v / 1000 + "k" : "$0")}
            />
            <Tooltip
              content={({ active, payload }) => {
                const d = payload?.[0]?.payload;
                return active && d ? (
                  <div className="tip">
                    <strong>
                      {groups[group]} · {d.label}
                      {group === "bmi" ? "–<" + (+d.label + 4) : ""}
                    </strong>
                    <p>{d.count} records</p>Mean {usd(d.mean)}
                    <br />
                    Median {usd(d.median)}
                  </div>
                ) : null;
              }}
            />
            {(["mean", "median"] as const).map(
              (k, i) =>
                visible[k] &&
                (group !== "age" && group !== "bmi" ? (
                  <Bar
                    key={k}
                    dataKey={k}
                    fill={i ? "#8973eb" : "#0aa990"}
                    maxBarSize={52}
                    radius={[5, 5, 0, 0]}
                    isAnimationActive={false}
                  />
                ) : (
                  <Area
                    key={k}
                    dataKey={k}
                    type="monotone"
                    stroke={i ? "#8973eb" : "#0aa990"}
                    strokeWidth={2.3}
                    fill={"url(#" + k + ")"}
                    isAnimationActive={false}
                  />
                )),
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <small>
        Training sample · {training[group].reduce((n, row) => n + row.count, 0)}{" "}
        records shown
        {group === "bmi" ? " · Four-unit bins, lower boundaries shown" : ""}
      </small>
      {full && (
        <details>
          <summary>View chart data</summary>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>{groups[group]}</th>
                  <th>Rows</th>
                  <th>Mean</th>
                  <th>Median</th>
                </tr>
              </thead>
              <tbody>
                {training[group].map((d) => (
                  <tr key={d.label}>
                    <td>{d.label}</td>
                    <td>{d.count}</td>
                    <td>{usd(d.mean, 2)}</td>
                    <td>{usd(d.median, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </section>
  );
}
export function Bars({
  values,
  signed = false,
}: {
  values: Record<string, number>;
  signed?: boolean;
}) {
  const entries = Object.entries(values).sort(
    (a, b) => Math.abs(b[1]) - Math.abs(a[1]),
  );
  const max = Math.max(...entries.map(([, v]) => Math.abs(v)), 1);
  return (
    <div className="bars">
      {entries.map(([key, v]) => (
        <div key={key}>
          <div className="row">
            <span>
              {key
                .replace("smoker", "smoking")
                .replace("_interaction", "")
                .replaceAll("_", " ")
                .replace("bmi", "BMI")
                .replace("age squared", "age²")
                .replace("smoking BMI", "Smoking × BMI")
                .replace("smoking age", "Smoking × age")
                .replace("age BMI", "Age × BMI")}
            </span>
            <strong>
              {signed && v > 0 ? "+" : ""}
              {usd(v, signed ? 2 : 0)}
            </strong>
          </div>
          <div className="track">
            <div
              style={{
                width: (Math.abs(v) * 100) / max + "%",
                background: v < 0 ? "#8973eb" : undefined,
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
