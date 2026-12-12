import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { RENDER_CAP } from "@/components/ui/selectFilter";

const root = join(__dirname, "..");

function sourceOf(...parts: string[]): string {
  return readFileSync(join(root, ...parts), "utf8").replace(/\r\n/g, "\n");
}

const dialog = sourceOf("components", "designworkshop", "AdoptLocalDraftDialog.tsx");
const page = sourceOf("app", "(protected)", "design-workshops", "page.tsx");

test("the search box is the SERVER'S, and the picker's own filter is off", () => {
  expect(dialog).toContain("<SearchInput");
  expect(dialog).toContain("search: term || undefined");
  expect(dialog).toContain("searchable={false}");
  expect(dialog).toContain('capHint="Use the search box above to find the rest');
});

test("it asks for exactly as many rows as the control draws", () => {
  expect(RENDER_CAP).toBe(80);
  expect(dialog).toContain("pageSize: RENDER_CAP");
  expect(dialog).toContain('import { RENDER_CAP } from "@/components/ui/selectFilter";');
});

test("the server's answer is NOT merged with what this browser happens to have cached", () => {
  expect(dialog).not.toContain("[...known, ...rows]");
  expect(dialog).toContain("setCandidates(found.items.map((row) => ({ id: row.id, label: labelFor(row) })))");
});

test("the page tells a stranded designer the whole next move, access included", () => {
  expect(page).toContain("Ask an admin to create one and add you as a designer.");
});
