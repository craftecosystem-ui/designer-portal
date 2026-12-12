import { expect, test } from "@playwright/test";

import {
  answersByQuestion,
  interviewDictationFields,
  mayPrefill,
  notesPatch,
  responsesToSend,
  statusPatch
} from "@/lib/interviewEdit";
import { instrumentRecordIsReadable, INSTRUMENT_CACHE_VERSION } from "@/lib/questionnaireInstrumentCache";
import { replayHeaders } from "@/lib/offline";
import {
  lockedQuestionIds,
  mayEditSitting
} from "@/lib/sittingAnswers";

test.describe("C1 — an edit never wipes the interview's notes", () => {
  test("unchanged notes are left out of the edit body", () => {
    expect(notesPatch("Met at the kiln", "Met at the kiln")).toEqual({});
    expect(notesPatch("  Met at the kiln ", "Met at the kiln")).toEqual({});
    expect(notesPatch(null, null)).toEqual({});
  });
  test("changed notes are sent, and an emptied box clears them deliberately", () => {
    expect(notesPatch("New note", "Old note")).toEqual({ notes: "New note" });
    expect(notesPatch("", "Old note")).toEqual({ notes: null });
  });
});

test.describe("H2 — nobody approves an interview by accident", () => {
  test("status is sent only on an edit, only when picked and different", () => {
    expect(statusPatch({ canPick: true, editing: false, picked: "APPROVED", stored: null })).toEqual({});
    expect(statusPatch({ canPick: false, editing: true, picked: "APPROVED", stored: "PENDING" })).toEqual({});
    expect(statusPatch({ canPick: true, editing: true, picked: "PENDING", stored: "PENDING" })).toEqual({});
    expect(statusPatch({ canPick: true, editing: true, picked: "APPROVED", stored: "PENDING" })).toEqual({ status: "APPROVED" });
  });
});

test.describe("H3 — instant transcription asks the interview's own artisans", () => {
  test("the interview id and the selected artisans travel as form fields", () => {
    expect(interviewDictationFields("int-1", ["a1", "a2"])).toEqual({ interviewId: "int-1", artisanIds: "a1,a2" });
    expect(interviewDictationFields(null, [])).toEqual({});
  });
});

test.describe("H4 — only changed answers are sent, and the prefill never overwrites", () => {
  const stored = answersByQuestion([
    { questionId: "q1", answerText: "Block printing" },
    { questionId: "q2", answerText: "21/10/2026" }
  ]);
  test("identical and blank answers are not sent", () => {
    expect(responsesToSend({ q1: "Block printing", q2: " 21/10/2026 ", q3: "  " }, stored)).toEqual([]);
  });
  test("a changed or new answer is sent, trimmed", () => {
    expect(responsesToSend({ q1: "Dabu printing ", q4: "Yes" }, stored)).toEqual([
      { questionId: "q1", answerText: "Dabu printing" },
      { questionId: "q4", answerText: "Yes" }
    ]);
  });
  test("a create with no shared entry sends every non-blank answer", () => {
    expect(responsesToSend({ q1: "x", q2: "" }, null)).toEqual([{ questionId: "q1", answerText: "x" }]);
  });
  test("the prefill fills only blank boxes the shared entry has not answered", () => {
    expect(mayPrefill("q2", "", undefined, stored)).toBe(false);
    expect(mayPrefill("q9", "", undefined, stored)).toBe(true);
    expect(mayPrefill("q9", "typed", "prefilled", null)).toBe(false);
    expect(mayPrefill("q9", "prefilled", "prefilled", null)).toBe(true);
  });
});

test.describe("H7 — the interview form opens offline", () => {
  const record = {
    key: "u1",
    schemaVersion: INSTRUMENT_CACHE_VERSION,
    fetchedAt: "2026-10-21T00:00:00Z",
    ownerUserId: "u1",
    sections: []
  };
  test("a stored copy is served only to the account that stored it", () => {
    expect(instrumentRecordIsReadable(record, "u1")).toBe(true);
    expect(instrumentRecordIsReadable(record, "u2")).toBe(false);
    expect(instrumentRecordIsReadable(record, null)).toBe(false);
    expect(instrumentRecordIsReadable({ ...record, schemaVersion: INSTRUMENT_CACHE_VERSION + 1 }, "u1")).toBe(false);
  });
});

test.describe("M5 — locks and per-answer refusals on the answer page", () => {
  const answers = [
    { questionId: "q1", answerText: "Priya's answer", answeredById: "priya" },
    { questionId: "q2", answerText: "Mine", answeredById: "me" },
    { questionId: "q3", answerText: "  ", answeredById: "priya" }
  ];
  test("an answer with text by somebody else is locked unless the reader is a content admin", () => {
    expect([...lockedQuestionIds(answers, "me", false)]).toEqual(["q1"]);
    expect(lockedQuestionIds(answers, "me", true).size).toBe(0);
  });
});

test.describe("M13 — queued creates carry an Idempotency-Key header", () => {
  test("the header is sent only when a key exists", () => {
    expect(replayHeaders({ idempotencyKey: "k-123" })).toEqual({ "Idempotency-Key": "k-123" });
    expect(replayHeaders({ idempotencyKey: null })).toEqual({});
  });
});

test.describe("L8 — a sitting's details can be corrected on the web", () => {
  test("the same people the server allows", () => {
    const base = { viewerId: "me", entryCreatedById: "x", formOwnerId: "y", isContentAdmin: false };
    expect(mayEditSitting(base)).toBe(false);
    expect(mayEditSitting({ ...base, entryCreatedById: "me" })).toBe(true);
    expect(mayEditSitting({ ...base, formOwnerId: "me" })).toBe(true);
    expect(mayEditSitting({ ...base, isContentAdmin: true })).toBe(true);
  });
});
