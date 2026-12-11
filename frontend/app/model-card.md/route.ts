import { readFile } from "node:fs/promises";
import path from "node:path";
export const dynamic = "force-static";
export async function GET() {
  const text = await readFile(
    path.resolve(process.cwd(), "../docs/model_card.md"),
    "utf8",
  );
  return new Response(
    process.env.NEXT_PUBLIC_DEMO === "1"
      ? text.replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
      : text,
    {
      headers: {
        "Content-Type": "text/markdown; charset=utf-8",
        "Content-Disposition": "attachment; filename=insureiq-model-card.md",
      },
    },
  );
}
