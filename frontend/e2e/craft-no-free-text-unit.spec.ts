import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";

import { expect, test } from "@playwright/test";

const ROOT = join(__dirname, "..");
const read = (rel: string) => readFileSync(join(ROOT, rel), "utf8");

function files(dir: string): string[] {
  const out: string[] = [];
  for (const name of readdirSync(join(ROOT, dir))) {
    const rel = join(dir, name);
    if (statSync(join(ROOT, rel)).isDirectory()) out.push(...files(rel));
    else if (/\.tsx?$/.test(name)) out.push(rel);
  }
  return out;
}

test("no screen has a free-text craft input", () => {
  const offenders: string[] = [];
  for (const file of [...files("components"), ...files("app")]) {
    const source = read(file);
    if (/name=["']craftName["']/.test(source) || /name=["']newCraftName["']/.test(source)) {
      offenders.push(relative(ROOT, join(ROOT, file)));
    }
  }
  expect(offenders, "a form still takes a typed craft name").toEqual([]);
  expect(read("components/forms/ArtisanForm.tsx")).not.toContain("Or new craft name");
});

const SHARED_DIGESTS: Record<string, string> = {
  "components/forms/CraftSelect.tsx": "f891d3054bce0aee4ad60a277fd9dfefc80cb6294fc0ed4db106a741ffdeed61",
  "lib/craftCatalogue.ts": "5c31b2fe1afeed68ee9c2641abd8f26998e6a7f564794e18496cd79096e94587",
  "e2e/fixtures/craft-catalogue.json": "33ee1b2655d0fa558f9d8c3a147cc056c434d4d867a81c966a99406be824c572"
};
const lf = (text: string) => text.replace(/\r\n/g, "\n");

test("the shared craft files match the pinned digests both portals carry", () => {
  for (const [file, digest] of Object.entries(SHARED_DIGESTS)) {
    expect(createHash("sha256").update(lf(read(file)), "utf8").digest("hex"), file).toBe(digest);
  }
});
