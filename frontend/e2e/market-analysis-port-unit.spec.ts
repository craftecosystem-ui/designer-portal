import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { analysePayload, type MarketFindingsPayload, type MarketRow } from "@/lib/marketAnalysis";

const RESOURCES = join(__dirname, "..", "..", "android", "app", "src", "test", "resources");

type MarketCase = {
  name: string;
  comment?: string;
  responses: MarketRow[];
  competitors: MarketRow[];
  bands: MarketRow[];
  swot: MarketRow[];
};

const cases: MarketCase[] = JSON.parse(readFileSync(join(RESOURCES, "dw-analysis-cases.json"), "utf8")).market;
const expected: Record<string, MarketFindingsPayload> = JSON.parse(
  readFileSync(join(RESOURCES, "dw-analysis-expected.json"), "utf8")
);

function show(value: unknown): string {
  if (typeof value === "number" && Object.is(value, -0)) return "-0";
  if (value === undefined) return "undefined";
  return JSON.stringify(value).replace(
    /[^\x20-\x7e]/g,
    (character) => `\\u${character.charCodeAt(0).toString(16).toUpperCase().padStart(4, "0")}`
  );
}

function differences(actual: unknown, golden: unknown, path = "$"): string[] {
  if (Array.isArray(golden) || Array.isArray(actual)) {
    if (!Array.isArray(actual) || !Array.isArray(golden)) return [`${path}: ${show(actual)} ≠ ${show(golden)}`];
    if (actual.length !== golden.length) {
      return [`${path}: ${actual.length} entries, expected ${golden.length}`];
    }
    return golden.flatMap((entry, index) => differences(actual[index], entry, `${path}[${index}]`));
  }
  const bothObjects =
    typeof golden === "object" && golden !== null && typeof actual === "object" && actual !== null;
  if (bothObjects) {
    const left = actual as Record<string, unknown>;
    const right = golden as Record<string, unknown>;
    const keys = [...new Set([...Object.keys(left), ...Object.keys(right)])].sort();
    return keys.flatMap((key) => differences(left[key], right[key], `${path}.${key}`));
  }
  if (typeof golden === "object" || typeof actual === "object") {
    if (!Object.is(actual, golden)) return [`${path}: ${show(actual)} ≠ ${show(golden)}`];
    return [];
  }
  return Object.is(actual, golden) ? [] : [`${path}: ${show(actual)} ≠ ${show(golden)}`];
}

const KNOWN_PORT_DIVERGENCES = new Set<string>();

for (const one of cases) {
  test(`market/${one.name} matches the backend byte for byte`, () => {
    if (KNOWN_PORT_DIVERGENCES.has(one.name)) test.fail();
    const actual = analysePayload({
      responses: one.responses,
      competitors: one.competitors,
      bands: one.bands,
      swot: one.swot
    });
    const golden = expected[`market/${one.name}`];
    expect(
      differences(actual, golden),
      `market/${one.name}${one.comment ? ` — ${one.comment}` : ""}`
    ).toEqual([]);
    expect(actual).toEqual(golden);
  });
}
