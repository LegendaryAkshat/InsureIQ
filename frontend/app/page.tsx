"use client";
import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  Columns2,
  Database,
  Focus,
  ShieldCheck,
  Wallet,
  BrainCircuit,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Charges, Bars } from "@/components/chart";
import { Stats } from "@/components/common";
import Wave from "@/components/wave";
import report from "../../docs/evaluation.json";
import { demo, percent, usd } from "@/lib/api";
export default function Home() {
  const m = report.metrics.primary.all;
  return (
    <>
      <section className="hero">
        <Wave />
        <div className="heroText">
          <div className="eyebrow">
            <BrainCircuit size={17} />
            {demo ? "XGBOOST · V1" : "EXPLAINABLE MACHINE LEARNING"}
          </div>
          <h1>Medical cost insights</h1>
          <p>
            Estimate annual charges, explore cost drivers and compare
            hypothetical profiles.
          </p>
          <div className="actions">
            <Button asChild>
              <Link href="/predict">
                {demo ? "Try a prediction" : "New prediction"}{" "}
                <ArrowRight size={17} />
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/compare">
                <Columns2 size={16} />
                Compare scenarios
              </Link>
            </Button>
          </div>
        </div>
      </section>
      <div className="sectionTitle">
        <h2>Model overview</h2>
        <Link href="/model-lab" className="textLink">
          Open Model Lab <ArrowUpRight size={15} />
        </Link>
      </div>
      <Stats
        explanations={[
          "R² measures how much variation in test charges the model explains. A score of 1 means a perfect fit.",
          "The average absolute difference between estimated and observed charges on the test set, in US dollars.",
          "181 of 201 observed charges fell within the model’s 90% prediction intervals. Coverage varies across groups.",
          "These 201 records were reserved for testing. Training used 935 other records and calibration used 201.",
        ]}
        items={[
          [
            "R² score",
            m.r2.toFixed(4),
            "Held-out evaluation",
            <Focus key="r" />,
          ],
          [
            "Mean absolute error",
            usd(m.mae, 2),
            "Per test prediction",
            <Wallet key="m" />,
          ],
          [
            "Interval coverage",
            percent(m.coverage),
            "90% nominal coverage",
            <ShieldCheck key="s" />,
          ],
          [
            "Test sample",
            String(m.n),
            "Held-out records",
            <Database key="d" />,
          ],
        ]}
      />
      <div className="columns">
        <Charges />
        <section className="card">
          <div className="row">
            <h2>Top cost drivers</h2>
            <Link
              className="icon"
              aria-label="Explore cost drivers"
              href="/analytics"
            >
              <ArrowUpRight size={19} />
            </Link>
          </div>
          <p className="sub">Mean absolute SHAP value · USD</p>
          <Bars
            values={Object.fromEntries(
              Object.entries(report.explanations.mean_absolute_usd).slice(0, 5),
            )}
          />
          <Link className="textLink" href="/analytics">
            View all features <ArrowRight size={15} />
          </Link>
        </section>
      </div>
      <details className="card">
        <summary>How the model works</summary>
        <p>
          XGBoost v1 learned from 935 training records. An independent set of
          201 records calibrated prediction intervals. A separate 201 records
          measured test performance. SHAP describes associations and cannot
          establish causes.
        </p>
        <Link className="textLink" href="/model-lab">
          Read model limitations <ArrowRight size={15} />
        </Link>
      </details>
    </>
  );
}
