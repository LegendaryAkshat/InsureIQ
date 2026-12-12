"use client";
import { useState } from "react";
import { Download, Info, X } from "lucide-react";
import { Button } from "./ui/button";
export function Title({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="title">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {children}
    </div>
  );
}
export function DownloadReport({
  data,
  name,
}: {
  data: unknown;
  name: string;
}) {
  return (
    <Button
      variant="outline"
      onClick={() => {
        const url = URL.createObjectURL(
          new Blob([JSON.stringify(data, null, 2)], {
            type: "application/json",
          }),
        );
        const link = document.createElement("a");
        link.href = url;
        link.download = "insureiq-" + name + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }}
    >
      <Download size={16} />
      Export report
    </Button>
  );
}
export function Stats({
  items,
  explanations,
}: {
  explanations?: string[];
  items: [string, string, string, React.ReactNode][];
}) {
  const [active, select] = useState<number | null>(null);
  return (
    <>
      <div className="stats">
        {items.map(([name, value, note, icon], index) => (
          <div className="card stat" key={name}>
            {explanations && (
              <button
                type="button"
                className="statInfo"
                aria-label={"Explain " + name}
                aria-expanded={active === index}
                aria-controls="metric-detail"
                onClick={() => select(active === index ? null : index)}
              >
                <Info size={15} />
              </button>
            )}
            <div className="statName">
              <span>{icon}</span>
              {name}
            </div>
            <strong>{value}</strong>
            <small>{note}</small>
          </div>
        ))}
      </div>
      {explanations && (
        <div
          id="metric-detail"
          hidden={active === null}
          className="metricDetail"
        >
          {active !== null && (
            <>
              <strong>{items[active][0]}</strong>
              <p>{explanations[active]}</p>
              <button
                className="icon"
                aria-label="Close explanation"
                onClick={() => select(null)}
              >
                <X size={17} />
              </button>
            </>
          )}
        </div>
      )}
    </>
  );
}
export function Notice({
  error,
  retry,
}: {
  error: string;
  retry?: () => void;
}) {
  return (
    <div role="alert" className="notice">
      {error}{" "}
      {retry && (
        <button className="textLink" onClick={retry}>
          Retry
        </button>
      )}
    </div>
  );
}
