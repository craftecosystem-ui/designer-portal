import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { buildOfflineReport, type OfflineReportInput, type ReportCase } from "@/lib/offlineReport/assemble";
import type { Registry } from "@/lib/offlineReport/builder";

const ROOT = join(__dirname, "..", "..");
const fixture = JSON.parse(readFileSync(join(ROOT, "shared", "report-parity", "workshop.json"), "utf8")) as OfflineReportInput & {
  cases: Array<ReportCase & { name: string }>;
};
const expected = JSON.parse(readFileSync(join(ROOT, "shared", "report-parity", "expected.json"), "utf8")) as {
  registryStages: string[];
  cases: Record<string, { meta: Record<string, unknown>; theme: Record<string, unknown>; blocks: unknown[]; warnings: string[] }>;
};
const registry = JSON.parse(
  readFileSync(join(ROOT, "android", "app", "src", "main", "assets", "design-workshop-schema.json"), "utf8")
) as Registry;

test("the fixture is built against the registry the server built it against", () => {
  expect(registry.stages.map((s) => s.key)).toEqual(expected.registryStages);
});

for (const kase of fixture.cases) {
  test.describe(`case ${kase.name}`, () => {
    const want = expected.cases[kase.name];
    const built = buildOfflineReport(registry, fixture, kase);

    test("the document's meta and theme match", () => {
      expect(built.document.meta).toEqual(want.meta);
      expect(built.document.theme).toEqual(want.theme);
    });

    test("every block matches, in order", () => {
      const got = JSON.parse(JSON.stringify(built.document.blocks)) as unknown[];
      for (let i = 0; i < Math.max(got.length, want.blocks.length); i += 1) {
        expect(got[i], `block ${i}`).toEqual(want.blocks[i]);
      }
    });

    test("the warnings match, word for word", () => {
      expect(built.warnings).toEqual(want.warnings);
    });
  });
}
