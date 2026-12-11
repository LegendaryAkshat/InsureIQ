"use client";
import {
  Activity,
  Clock3,
  RefreshCw,
  Server,
  TriangleAlert,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Title, DownloadReport, Stats, Notice } from "@/components/common";
import { demo, useRead, percent } from "@/lib/api";
import { Worker, Simulation, type Telemetry } from "@/components/telemetry";
import experiment from "../../../docs/drift.json";
type Entry = {
  day: string;
  route: string;
  status: number;
  requests: number;
  total_ms: number;
};
type Drift = {
  version: string;
  window: string | null;
  statistics: Record<string, number>;
};
export default function Monitoring() {
  const activity = useRead<Entry[]>("/api/v1/activity");
  const drift = useRead<Drift>("/api/v1/drift");
  const telemetry = useRead<Telemetry>("/api/v1/telemetry");
  if (demo)
    return (
      <>
        <Title
          title="Monitoring"
          description="This precomputed demo shows a simulated distribution shift. Live request history and telemetry are unavailable."
        />
        <Simulation />
      </>
    );
  const data = activity.data;
  const info = drift.data;
  const refresh = () => {
    activity.refresh();
    drift.refresh();
    telemetry.refresh();
  };
  const error = activity.error || drift.error || telemetry.error;
  const count = data?.reduce((s, r) => s + r.requests, 0) ?? 0;
  const errors =
    data?.reduce((s, r) => s + (r.status >= 400 ? r.requests : 0), 0) ?? 0;
  const total = data?.reduce((s, r) => s + r.total_ms, 0) ?? 0;
  return (
    <>
      <Title
        title="Monitoring"
        description="Recorded inference activity across seven UTC calendar days."
      >
        <div className="flex gap-2 flex-wrap">
          <Button variant="outline" onClick={refresh}>
            <RefreshCw size={15} />
            Refresh
          </Button>
          {data && info && telemetry.data && (
            <DownloadReport
              name="activity"
              data={{
                activity: data,
                drift: info,
                worker: telemetry.data,
                synthetic: experiment,
              }}
            />
          )}
        </div>
      </Title>
      {error ? (
        <Notice error={error} retry={refresh} />
      ) : !data || !info || !telemetry.data ? (
        <div className="card motion-safe:animate-pulse min-h-44" role="status">
          Loading activity…
        </div>
      ) : (
        <>
          <Stats
            items={[
              [
                "Model version",
                info.version,
                "Loaded model",
                <Server key="v" />,
              ],
              [
                "Requests",
                count.toLocaleString("en-US"),
                "Recorded inference calls",
                <Activity key="q" />,
              ],
              [
                "Mean latency",
                count ? (total / count).toFixed(1) + " ms" : "—",
                "Handler duration",
                <Clock3 key="t" />,
              ],
              [
                "Error rate",
                count ? percent(errors / count) : "—",
                errors + " recorded errors",
                <TriangleAlert key="e" />,
              ],
            ]}
          />
          <Worker value={telemetry.data} />
          <section className="card">
            <h2>Input drift</h2>
            {info.window ? (
              <>
                <p>{info.window}</p>
                {!info.window.startsWith("Synthetic") &&
                  Object.entries(info.statistics).map(([name, v]) => (
                    <div className="row" key={name}>
                      {name}
                      <strong>{v.toFixed(4)}</strong>
                    </div>
                  ))}
              </>
            ) : (
              <p className="mt-2">
                No drift report is available for this version. Request counts
                alone cannot establish changes in accuracy.
              </p>
            )}
          </section>
          <Simulation />
          <section className="card mt-5">
            <h2>Request history</h2>
            <p className="sub">
              Daily totals by endpoint and HTTP status. Excludes unmatched
              requests and middleware rejections.
            </p>
            {!count ? (
              <p className="mt-4">
                No recorded activity yet. Run a prediction and refresh this
                page.
              </p>
            ) : (
              <div className="scroll mt-4" tabIndex={0}>
                <table>
                  <thead>
                    <tr>
                      <th>Date (UTC)</th>
                      <th>Endpoint</th>
                      <th>Status</th>
                      <th>Requests</th>
                      <th>Mean latency</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...data].reverse().map((r) => (
                      <tr key={r.day + r.route + r.status}>
                        <td>{r.day}</td>
                        <td>{r.route}</td>
                        <td>{r.status}</td>
                        <td>{r.requests}</td>
                        <td>{(r.total_ms / r.requests).toFixed(1)} ms</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
}
