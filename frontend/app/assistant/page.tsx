"use client";
import { useState } from "react";
import { Bot, BookOpen, ArrowRight } from "lucide-react";
import { Title } from "@/components/common";
import { Button } from "@/components/ui/button";
import { demo } from "@/lib/api";
import answers from "@/lib/answers.json";
import examples from "@/lib/examples.json";

const topics = [
  ["Estimate", "get_prediction"],
  ["Cost drivers", "explain_prediction"],
  ["Comparison", "compare_scenarios"],
  ["Validation", "get_validation"],
  ["Test results", "get_model_metrics"],
  ["Uncertainty", "explain_interval"],
  ["Limitations", "get_model_limitations"],
  ["Drift", "get_drift"],
] as const;
export default function Assistant() {
  const [index, choose] = useState(1);
  const [status, setStatus] = useState<
    "offline" | "pending" | "verified" | "error"
  >("offline");
  const item = answers[index];
  const enabled = !demo && process.env.NEXT_PUBLIC_LOCAL_ASSISTANT === "1";
  function select(i: number) {
    choose(i);
    setStatus("offline");
  }
  async function verify() {
    setStatus("pending");
    try {
      const response = await fetch("http://127.0.0.1:8118/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ index }),
        signal: AbortSignal.timeout(65000),
      });
      if (!response.ok) throw new Error();
      const result = await response.json();
      if (
        result.answer !== item.answer ||
        result.tool !== item.tool ||
        result.source !== item.source
      )
        throw new Error();
      setStatus("verified");
    } catch {
      setStatus("error");
    }
  }
  return (
    <>
      <Title
        title="Explanation assistant"
        description="Explore the frozen model using four synthetic profiles. Choose a topic to see its supporting evidence."
      />
      <div className="pair">
        <section className="card min-w-0">
          <h2 className="flex items-center gap-2">
            <Bot size={20} />
            Ask about the model
          </h2>
          <fieldset
            disabled={status === "pending"}
            className="grid gap-5 mt-5 min-w-0"
          >
            <label>
              Topic
              <select
                className="w-full"
                value={item.tool}
                onChange={(e) =>
                  select(answers.findIndex((x) => x.tool === e.target.value))
                }
              >
                {topics.map(([label, value]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Question
              <select
                className="w-full min-w-0"
                value={index}
                onChange={(e) => select(Number(e.target.value))}
              >
                {answers.map(
                  (x, i) =>
                    x.tool === item.tool && (
                      <option key={i} value={i}>
                        {x.question}
                      </option>
                    ),
                )}
              </select>
            </label>
            {enabled && (
              <>
                <Button onClick={verify}>
                  {status === "pending" ? "Verifying…" : "Verify with Gemini"}
                  <ArrowRight size={16} />
                </Button>
                <p className="sub">
                  Sends this fixed question to Gemini through your local ADK
                  service. API charges may apply.
                </p>
              </>
            )}
          </fieldset>
        </section>
        <section className="card min-w-0" aria-live="polite">
          <div className="eyebrow">
            {status === "verified"
              ? "Verified tool call · Gemini via ADK"
              : "Precomputed answer · v1"}
          </div>
          <h2 className="my-4">{item.question}</h2>
          <p className="leading-relaxed">{item.answer}</p>
          <p className="sub mt-5 break-all">
            <BookOpen size={15} className="inline" /> {item.source} ·{" "}
            {item.tool}
          </p>
          {status === "error" && (
            <p role="alert" className="mt-4">
              No verified Gemini response. Check the local service and its
              request limit. The precomputed answer remains visible.
            </p>
          )}
        </section>
      </div>
      <section className="card mt-5">
        <h2>Synthetic examples</h2>
        <div className="grid gap-4 mt-4 sm:grid-cols-2">
          {examples.map(({ profile: p }, i) => (
            <div key={i}>
              <strong>
                Example {i + 1} · Age {p.age}
              </strong>
              <p className="sub">
                BMI {p.bmi} · {p.sex} · {p.children} dependents · smoker{" "}
                {p.smoker} · {p.region}
              </p>
            </div>
          ))}
        </div>
      </section>
      <p className="sub mt-4">
        Educational estimates only. No medical advice, insurance quotes or
        eligibility decisions.
      </p>
    </>
  );
}
