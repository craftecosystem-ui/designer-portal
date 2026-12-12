import { expect, test } from "@playwright/test";

import { bodyWithRepickedReference } from "@/lib/offline";

const queuedTool = (extra: Record<string, unknown> = {}) =>
  JSON.stringify({
    toolkitName: "Chisel set",
    craftName: "Bandhani",
    craftId: "crf_x",
    craftIds: ["crf_x", "crf_z"],
    artisanId: "art_a",
    artisanIds: ["art_a"],
    ...extra
  });

test("re-pointing a queued tool's craft rewrites the LIST as well as the column", () => {
  const body = bodyWithRepickedReference(queuedTool(), "craftId", "crf_y");
  expect(body).not.toBeNull();
  const parsed = JSON.parse(body as string);
  expect(parsed.craftId).toBe("crf_y");
  expect(parsed.craftIds).toEqual(["crf_y", "crf_z"]);
  expect(parsed.toolkitName).toBe("Chisel set");
  expect(parsed.craftName).toBe("Bandhani");
  expect(parsed.artisanIds).toEqual(["art_a"]);
});

test('"none of them" DROPS the id from the list rather than nulling the list', () => {
  const body = bodyWithRepickedReference(queuedTool({ craftIds: ["crf_x"] }), "craftId", null);
  const parsed = JSON.parse(body as string);
  expect(parsed.craftId).toBeNull();
  expect(parsed.craftIds).toEqual([]);

  const artisan = JSON.parse(bodyWithRepickedReference(queuedTool(), "artisanId", null) as string);
  expect(artisan.artisanId).toBeNull();
  expect(artisan.artisanIds).toEqual([]);
  expect(artisan.craftIds).toEqual(["crf_x", "crf_z"]);
});

test("re-pointing at an id the list already holds does not put it in twice", () => {
  const parsed = JSON.parse(bodyWithRepickedReference(queuedTool(), "craftId", "crf_z") as string);
  expect(parsed.craftIds).toEqual(["crf_z"]);
  expect(parsed.craftId).toBe("crf_z");
});
