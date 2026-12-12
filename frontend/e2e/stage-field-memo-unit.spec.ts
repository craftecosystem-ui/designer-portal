import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { fieldReadsRow } from "@/components/designworkshop/FieldInput";
import type { DwEntity } from "@/lib/designWorkshops";

const ROOT = join(__dirname, "..");
const SCHEMA = join(ROOT, "..", "android", "app", "src", "main", "assets", "design-workshop-schema.json");
const registry = JSON.parse(readFileSync(SCHEMA, "utf8")) as { stages: Array<{ key: string; entities: DwEntity[] }> };
const pairs = registry.stages.flatMap((stage) => stage.entities.flatMap((entity) => entity.fields.map((field) => ({ entity, field }))));

test("the registry dump is the one this spec reasons over", () => {
  expect(pairs.length).toBeGreaterThan(300);
});

test("a reference, a multi-select and a derived amount are always re-drawn with their record", () => {
  for (const { entity, field } of pairs) {
    if (field.type === "REF" || field.type === "MULTI_ENUM") expect(fieldReadsRow(entity, field), `${entity.key}.${field.key}`).toBe(true);
    if (field.derivedKind) expect(fieldReadsRow(entity, field), `${entity.key}.${field.key} is derived`).toBe(true);
  }
});

test("prose, rich text and plain choices are not re-drawn for a sibling's keystroke", () => {
  const plain = pairs.filter(({ field }) => ["LONG_TEXT", "RICH_TEXT", "BOOL", "ENUM", "TAGS", "TIME"].includes(field.type));
  expect(plain.length).toBeGreaterThan(50);
  for (const { entity, field } of plain) expect(fieldReadsRow(entity, field), `${entity.key}.${field.key}`).toBe(false);
});

test("an unknown field type is assumed to read its record", () => {
  const [{ entity, field }] = pairs;
  expect(fieldReadsRow(entity, { ...field, type: "SOMETHING_NEW" as never })).toBe(true);
});
