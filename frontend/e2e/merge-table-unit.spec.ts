import { expect, test } from "@playwright/test";

import { choicesPayload, defaultChoices, type MergeField } from "@/lib/duplicates";

const fields: MergeField[] = [
  { key: "name", label: "Name", a: "Lakshmi Devi", b: "Laxmi Devi", default: "A", options: ["A", "B"], defaults: { A: "A", B: "B" } },
  { key: "phone", label: "Phone", a: null, b: "9829012345", default: "B", options: ["A", "B"], defaults: { A: "B", B: "B" } },
  { key: "notes", label: "Notes", a: "Old blocks", b: "Dabu", default: "BOTH", options: ["A", "B", "BOTH"], defaults: { A: "BOTH", B: "BOTH" } },
  { key: "aadhaar", label: "Aadhaar", a: null, b: "XXXX XXXX 9012", default: "B", options: ["B"], locked: true }
];

test("defaults follow the survivor, and the server's per-survivor defaults win", () => {
  expect(defaultChoices(fields, "A")).toEqual({ name: "A", phone: "B", notes: "BOTH", aadhaar: "B" });
  expect(defaultChoices(fields, "B")).toEqual({ name: "B", phone: "B", notes: "BOTH", aadhaar: "B" });
});

test("locked rows and choices a field does not offer are not sent", () => {
  expect(choicesPayload(fields, { name: "B", phone: "A", notes: "BOTH", aadhaar: "A" })).toEqual({ name: "B", phone: "A", notes: "BOTH" });
  expect(choicesPayload(fields, { name: "BOTH" })).toEqual({});
});
