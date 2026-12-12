import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const ROOT = join(__dirname, "..");
const read = (relative: string) => readFileSync(join(ROOT, relative), "utf8");

function stripComments(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/^\s*\/\/.*$/gm, "");
}

const DASHBOARD = read("app/(protected)/dashboard/page.tsx");
const DASHBOARD_CODE = stripComments(DASHBOARD);
const HOOK = read("components/dashboard/useMegaCards.ts");
const HOOK_CODE = stripComments(HOOK);
const TAILWIND = read("tailwind.config.ts");

test.describe("the group tones are real ramps", () => {
  for (const tone of ["archive", "errand", "steward", "mango"] as const) {
    test(`\`${tone}\` declares eleven rungs on one hue`, () => {
      const block = new RegExp(`const ${tone} = \\{([\\s\\S]*?)\\n\\};`).exec(TAILWIND);
      expect(block, `tailwind.config.ts declares no \`const ${tone}\` ramp`).not.toBeNull();
      const body = block![1];

      const rungs = [...body.matchAll(/^\s*(\d+):/gm)].map((match) => match[1]);
      expect(
        rungs,
        `\`${tone}\` must carry purple's own eleven rungs — a chip swap has to change hue and nothing else`
      ).toEqual(["50", "100", "200", "300", "400", "500", "600", "700", "800", "900", "950"]);

      const hues = new Set([...body.matchAll(/oklch\([\d.]+ [\d.]+ (\d+)/g)].map((match) => match[1]));
      expect(hues.size, `\`${tone}\` mixes ${[...hues].join(", ")} — one hue per ramp, like every other one here`).toBe(1);

      expect(body).toContain("/ <alpha-value>)");
      expect(body, "a themed ramp must not resolve through a custom property — it would invert").not.toContain("rgb(var(");
    });
  }
});

test.describe("collapsed by default, and correctly announced", () => {

  test("every storage touch is wrapped, because the accessor itself can throw", () => {
    const reads = [...HOOK_CODE.matchAll(/window\.localStorage/g)];
    expect(reads.length, "the hook stopped using localStorage; update this test deliberately").toBeGreaterThan(0);
    expect((HOOK_CODE.match(/try \{/g) ?? []).length).toBeGreaterThanOrEqual(2);
    expect((HOOK_CODE.match(/\} catch/g) ?? []).length).toBeGreaterThanOrEqual(2);
  });
});

test.describe("two in a row on a large screen, one on a phone", () => {

  test("a shut card counts the sibling destination it hides", () => {
    expect(DASHBOARD_CODE).toContain('const siblings = group.id === "designers" ? 1 : 0;');
    expect(DASHBOARD_CODE).toContain("count={members.length + siblings}");
  });
});

test.describe("My questionnaires is a card the size of a tile", () => {
  test("it is a grid child rather than a sibling of the grid", () => {
    const grid = /<div className="grid grid-cols-1 gap-3 sm:grid-cols-2">([\s\S]*?)\n                  <\/div>/.exec(
      DASHBOARD_CODE
    );
    expect(grid, "the tile grid is no longer where this spec expects it").not.toBeNull();
    expect(grid![1]).toContain("<EntryPointCard");
  });
});
