import { expect, test } from "@playwright/test";

import type { DuplicateCandidate } from "@/lib/duplicates";
import {
  bodyWithAcknowledged,
  differentPersonEntry,
  possibleDuplicateSentence,
  samePersonEntry,
  type OutboxEntry
} from "@/lib/offline";

const candidate: DuplicateCandidate = {
  artisan: { id: "existing-1", name: "Giriraj Prasaad", place: "Bhuj" },
  score: 0.86,
  band: "LIKELY",
  reasons: [{ code: "NAME", label: "Names 92% alike" }]
};

function entry(): OutboxEntry {
  return {
    id: 7,
    label: "Artisan · Giriraj Prasad",
    createdAt: 0,
    endpoint: "/artisans",
    method: "POST",
    body: JSON.stringify({ name: "Giriraj Prasad", duplicateAcknowledged: [] }),
    media: [],
    attempts: 1,
    failure: possibleDuplicateSentence([candidate]),
    possibleDuplicate: { candidates: [candidate] }
  };
}

test("the row names the person it may be", () => {
  expect(possibleDuplicateSentence([candidate])).toBe("Not saved yet. This looks like Giriraj Prasaad (Bhuj).");
});

test("Same person points the entry at the existing record and clears the question", () => {
  const next = samePersonEntry(entry(), "existing-1");
  expect(next.created).toBe(true);
  expect(next.createdId).toBe("existing-1");
  expect(next.attachedToExisting).toBe(true);
  expect(next.failure).toBeNull();
  expect(next.possibleDuplicate).toBeNull();
  expect(next.body).toBe(entry().body);
});

test("Different person re-sends with the candidates acknowledged", () => {
  const next = differentPersonEntry(entry());
  expect(JSON.parse(next.body).duplicateAcknowledged).toEqual(["existing-1"]);
  expect(next.failure).toBeNull();
  expect(next.created).toBeUndefined();
  expect(JSON.parse(bodyWithAcknowledged(next.body, ["existing-1", "b"])).duplicateAcknowledged).toEqual(["existing-1", "b"]);
});
