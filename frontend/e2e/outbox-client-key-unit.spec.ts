import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { outboxMintsClientKey } from "@/lib/offline";

const OFFLINE_SOURCE = readFileSync(join(__dirname, "..", "lib", "offline.ts"), "utf8");

function functionBody(source: string, opener: string): string {
  const start = source.indexOf(opener);
  expect(start, `\`${opener}\` is still in lib/offline.ts`).toBeGreaterThan(-1);
  const rest = source.slice(start);
  const end = rest.indexOf("\n}");
  expect(end, `\`${opener}\` still closes at column 0`).toBeGreaterThan(-1);
  return rest.slice(0, end);
}

test("the four guarded create routes get a key", () => {
  for (const endpoint of ["/workshops", "/products", "/tools", "/processes"]) {
    expect(outboxMintsClientKey({ endpoint, method: "POST" }), endpoint).toBe(true);
  }
});

test("artisans and crafts do not, because they are already idempotent under a better key", () => {
  expect(outboxMintsClientKey({ endpoint: "/artisans", method: "POST" })).toBe(false);
  expect(outboxMintsClientKey({ endpoint: "/crafts", method: "POST" })).toBe(false);
});

test("a correction never gets one, whatever it is a correction to", () => {
  for (const endpoint of ["/workshops/w1", "/products/p1", "/tools/t1", "/processes/pr1"]) {
    expect(outboxMintsClientKey({ endpoint, method: "PATCH" }), endpoint).toBe(false);
  }
  expect(outboxMintsClientKey({ endpoint: "/products", method: "PATCH" })).toBe(false);
});

test("a create of something else — a rating, a questionnaire, a media-only entry — gets none", () => {
  for (const endpoint of ["/design-ratings", "/questionnaire/interviews", "/questionnaires", "/media/complete"]) {
    expect(outboxMintsClientKey({ endpoint, method: "POST" }), endpoint).toBe(false);
  }
});

test("a sub-path of a guarded route is not the guarded route", () => {
  expect(outboxMintsClientKey({ endpoint: "/tools/t1/artisans", method: "POST" })).toBe(false);
  expect(outboxMintsClientKey({ endpoint: "/workshops/access-requests", method: "POST" })).toBe(false);
  expect(outboxMintsClientKey({ endpoint: "/workshops/unmapped/map", method: "POST" })).toBe(false);
});

test("an entry with no key adds no key, so an older entry replays byte for byte", () => {
  const merge = functionBody(OFFLINE_SOURCE, "function bodyWithClearances(");
  expect(merge, "no clearances and no key means the stored body, untouched").toContain(
    "if (cleared.length === 0 && !clientKey) return entry.body;"
  );
  expect(merge, "and the write itself is guarded").toContain("if (clientKey) record.clientKey");
});
