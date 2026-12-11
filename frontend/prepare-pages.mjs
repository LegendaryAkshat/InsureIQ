import { copyFileSync, readdirSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";

// Some Next exports nest segment data on Windows. Pages serves exact paths.
for (const file of readdirSync("out", { recursive: true })) {
  if (
    basename(file) !== "__PAGE__.txt" ||
    !basename(dirname(file)).startsWith("__next.")
  )
    continue;
  copyFileSync(join("out", file), join("out", dirname(file) + ".__PAGE__.txt"));
}
writeFileSync("out/.nojekyll", "");
