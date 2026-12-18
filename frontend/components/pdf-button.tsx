import { useState } from "react";
import { FileDown } from "lucide-react";
import type { Explanation } from "./profiles";
import { Button } from "./ui/button";

export function PdfButton({
  result,
  reference,
}: {
  result: Explanation;
  reference?: number;
}) {
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState(false);
  async function download() {
    setBusy(true);
    fail(false);
    try {
      const { report } = await import("@/lib/report");
      const blob = await report(result, reference);
      const link = document.createElement("a");
      const url = URL.createObjectURL(blob);
      link.href = url;
      link.download =
        reference === undefined
          ? "insureiq-prediction.pdf"
          : "insureiq-simulation.pdf";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    } catch {
      fail(true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div>
      <Button variant="outline" disabled={busy} onClick={download}>
        <FileDown size={16} />
        {busy ? "Preparing PDF…" : "Download PDF"}
      </Button>
      {error && <p role="alert">PDF unavailable. Please retry.</p>}
    </div>
  );
}
