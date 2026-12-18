import { PDFDocument, StandardFonts, rgb } from "pdf-lib";
import { usd } from "./api";
import { waterfall, signed } from "./waterfall";
import type { Explanation } from "@/components/profiles";

export async function report(result: Explanation, reference?: number) {
  const doc = await PDFDocument.create();
  doc.setTitle("InsureIQ | Annual medical charges");
  const page = doc.addPage([595, 842]);
  const regular = await doc.embedFont(StandardFonts.Helvetica);
  const bold = await doc.embedFont(StandardFonts.HelveticaBold);
  const ink = rgb(0.06, 0.15, 0.24),
    teal = rgb(0.02, 0.44, 0.4),
    purple = rgb(0.42, 0.29, 0.7),
    muted = rgb(0.31, 0.39, 0.47),
    white = rgb(1, 1, 1),
    track = rgb(0.93, 0.95, 0.97);
  function label(
    text: string,
    x: number,
    y: number,
    size = 11,
    color = ink,
    heavy = false,
    right = false,
  ) {
    const font = heavy ? bold : regular;
    page.drawText(text, {
      x: right ? x - font.widthOfTextAtSize(text, size) : x,
      y: 842 - y,
      size,
      font,
      color,
    });
  }
  function rect(
    x: number,
    y: number,
    width: number,
    height: number,
    color = track,
  ) {
    page.drawRectangle({ x, y: 842 - y - height, width, height, color });
  }
  const {
    estimated_charges: amount,
    prediction_interval: interval,
    model,
    warnings,
  } = result.prediction;
  rect(0, 0, 595, 90, ink);
  label("InsureIQ", 40, 42, 22, white, true);
  label("Annual medical charges   /   USD", 40, 65, 11, white);
  label(model.name + "  " + model.version, 555, 42, 12, white, true, true);
  label(
    new Date().toISOString().slice(0, 10) + "  UTC",
    555,
    65,
    10,
    white,
    false,
    true,
  );
  label("ANNUAL ESTIMATE", 40, 130, 10, muted, true);
  label(usd(amount, 2), 40, 170, 30, teal, true);
  label(
    interval.nominal_coverage * 100 + "% PREDICTION INTERVAL",
    290,
    130,
    10,
    muted,
    true,
  );
  label(
    usd(interval.lower, 2) + "  to  " + usd(interval.upper, 2),
    290,
    165,
    16,
    ink,
    true,
  );
  rect(40, 192, 515, 38, rgb(0.9, 0.97, 0.95));
  label(
    reference === undefined
      ? "Individual charges can fall outside the interval."
      : "Reference " +
          usd(reference, 2) +
          "     /     Change " +
          signed(amount - reference) +
          "     /     Hypothetical scenario",
    53,
    216,
    11,
    teal,
    true,
  );
  label("SHAP waterfall", 40, 272, 18, ink, true);
  label(
    "Teal adds to the estimate. Purple subtracts. Each bar starts at the previous total.",
    40,
    295,
    11,
    muted,
  );
  const { rows, position } = waterfall(result);
  label("Model baseline", 40, 333, 12, ink, true);
  label(usd(result.baseline, 2), 555, 333, 12, ink, true, true);
  rows.forEach(({ name, from, to, value }, i) => {
    const y = 366 + i * 38;
    const x = 200 + position(Math.min(from, to)) * 240;
    rect(200, y - 10, 240, 11);
    rect(
      x,
      y - 10,
      Math.max(1, Math.abs(position(from) - position(to)) * 240),
      11,
      value >= 0 ? teal : purple,
    );
    label(name, 40, y);
    label(signed(value), 555, y, 11, value >= 0 ? teal : purple, true, true);
  });
  rect(40, 627, 515, 1);
  label("Estimated annual charges", 40, 653, 13, ink, true);
  label(usd(amount, 2), 555, 653, 14, teal, true, true);
  label(
    warnings.join(" ") || "Amounts are rounded independently to cents.",
    40,
    677,
    10,
    muted,
  );
  rect(0, 709, 595, 133, track);
  label("How to read this report", 40, 741, 12, ink, true);
  label(
    "Interval coverage applies across similar cases. Individual outcomes can vary.",
    40,
    764,
    11,
    muted,
  );
  label(
    "Model associations do not establish cause or guarantee savings.",
    40,
    783,
    11,
    muted,
  );
  label(
    "Educational estimate only. This is neither an insurance quote nor medical advice.",
    40,
    802,
    11,
    muted,
  );
  return new Blob([new Uint8Array(await doc.save())], {
    type: "application/pdf",
  });
}
