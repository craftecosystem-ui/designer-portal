import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { syncPassLanded, syncPassNote } from "@/components/sketches/syncNote";
const RATINGS_SOURCE = readFileSync(join(__dirname, "..", "components", "sketches", "ratingsApi.ts"), "utf8");

const CLEAN = {
  workshopsCreated: 0,
  stagesSent: 1,
  mediaUploaded: 1,
  failed: 0,
  pending: 0,
  stoppedOffline: false
};

test("only a pass that carried everything may say the repository has it", () => {
  expect(syncPassNote(CLEAN, "this file is")).toBe("Saved, and uploaded.");
  expect(syncPassLanded(CLEAN)).toBe(true);
});

test("a pass another tab is already running is not a pass that sent anything", () => {
  const declined = { ...CLEAN, stagesSent: 0, mediaUploaded: 0, pending: 3 };
  expect(syncPassLanded(declined)).toBe(false);
  const note = syncPassNote(declined, "this file is");
  expect(note).not.toContain("Saved, and uploaded");
  expect(note, "the designer needs to know something else is carrying it").toContain(
    "Another sync is already running"
  );
});

test("an offline pass and a refused pass each say which they were", () => {
  const offline = { ...CLEAN, stagesSent: 0, mediaUploaded: 0, stoppedOffline: true, pending: 1 };
  expect(syncPassNote(offline, "this file is")).toContain("when you're back online");
  expect(syncPassLanded(offline)).toBe(false);

  const refused = { ...CLEAN, failed: 1, pending: 1 };
  expect(syncPassNote(refused, "this file is"), "a refusal is not a signal problem").toContain(
    "couldn't be uploaded"
  );
  expect(syncPassLanded(refused)).toBe(false);
});

test("a pass that ran and left work behind does not report an all-clear either", () => {
  const partial = { ...CLEAN, pending: 2 };
  expect(syncPassLanded(partial)).toBe(false);
  expect(syncPassNote(partial, "this file is")).toContain("still waiting to upload");
});

test("a rating that never reached the server is queued, and one the server refused is not", () => {
  const fn = RATINGS_SOURCE.slice(RATINGS_SOURCE.indexOf("export async function submitOrQueueDesignRating("));
  expect(fn, "the nested key this route answers with").toContain("savedIdIn: RATING_SAVED_IN");
  expect(RATINGS_SOURCE).toContain('const RATING_SAVED_IN = "rating"');
  expect(fn, "only a request the server never saw may be replayed").toContain(
    "if (isTransient(error) && !(error instanceof ApiError)) return queue();"
  );
  expect(fn, "a 403 on your own record must not be replayed for ever").toContain("throw error;");
  expect(fn).toContain("ratedAt: new Date().toISOString()");
  expect(fn, "the network is still tried first, always").toContain("await submitDesignRating(body)");
});
