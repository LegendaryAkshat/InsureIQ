"use client";
import { useCallback, useEffect, useState } from "react";
export const demo = process.env.NEXT_PUBLIC_DEMO === "1";
export const cardPath = (demo ? "/InsureIQ-Demo" : "") + "/model-card.md";
export const base = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
export async function api<T>(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(base + path, {
    cache: "no-store",
    signal: signal
      ? AbortSignal.any([signal, AbortSignal.timeout(15000)])
      : AbortSignal.timeout(15000),
    ...(body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {}),
  }).catch(() => {
    throw new Error(
      "Cannot reach the API. Check the local server and try again.",
    );
  });
  if (!response.ok)
    throw new Error(
      response.status === 429
        ? "Request limit reached. Try again in a minute."
        : response.status === 422
          ? "Check the profile values and try again."
          : "The service is unavailable. Check model readiness and try again.",
    );
  return response.json();
}
export function useRead<T>(path: string) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [key, setKey] = useState(0);
  const refresh = useCallback(() => setKey((v) => v + 1), []);
  useEffect(() => {
    if (demo) return;
    const ctrl = new AbortController();
    setError("");
    setData(undefined);
    api<T>(path, undefined, ctrl.signal)
      .then((v) => {
        if (!ctrl.signal.aborted) setData(v);
      })
      .catch((e) => {
        if (!ctrl.signal.aborted) setError(e.message);
      });
    return () => ctrl.abort();
  }, [path, key]);
  return { data, error, refresh };
}
export const usd = (value: number, digits = 0) =>
  value.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
export const percent = (v: number) => (v * 100).toFixed(2) + "%";
