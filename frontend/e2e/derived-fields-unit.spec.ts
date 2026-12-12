import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { deriveValue } from "@/lib/derivedFields";
import type { DwEntryData, DwField, DwFieldType, DwValue } from "@/lib/designWorkshops";

const FIXTURE = join(__dirname, "fixtures", "derived-field-cases.json");

type GoldenCase = {
  name: string;
  type: string;
  derivedKind: string;
  derivedFrom: string[];
  row: Record<string, DwValue>;
  expected: DwValue | null;
};

const golden = JSON.parse(readFileSync(FIXTURE, "utf8")) as { cases: GoldenCase[] };

function fieldOf(type: string, derivedKind: string, derivedFrom: string[]): DwField {
  return {
    key: "derived",
    label: "Derived",
    type: type as DwFieldType,
    tier: "STANDARD",
    required: false,
    derivedKind: derivedKind as DwField["derivedKind"],
    derivedFrom
  };
}

test("every case answers exactly what the server answered", () => {
  expect(golden.cases.length).toBe(45);

  const disagreements: string[] = [];
  for (const kase of golden.cases) {
    const actual = deriveValue(fieldOf(kase.type, kase.derivedKind, kase.derivedFrom), kase.row as DwEntryData);
    const same = Object.is(actual, kase.expected) || (actual === null && kase.expected === null);
    if (!same) {
      disagreements.push(`${kase.name}: server ${JSON.stringify(kase.expected)}, web ${JSON.stringify(actual)}`);
    }
  }
  expect(disagreements).toEqual([]);
});
