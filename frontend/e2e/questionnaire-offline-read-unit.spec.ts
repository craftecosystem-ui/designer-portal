import { expect, test } from "@playwright/test";

import {
  QUESTIONNAIRE_FORM_CACHE_VERSION,
  cacheRecordIsReadable,
  questionnaireCacheKey,
  type CachedQuestionnaireForm
} from "@/lib/questionnaireFormCache";
import type { QForm } from "@/lib/questionnaireForms";

function cachedForm(over: Partial<CachedQuestionnaireForm> = {}): CachedQuestionnaireForm {
  const form = { id: "q1", version: 4, sections: [] } as unknown as QForm;
  return {
    key: questionnaireCacheKey("q1", true),
    schemaVersion: QUESTIONNAIRE_FORM_CACHE_VERSION,
    fetchedAt: "2026-08-27T10:00:00.000Z",
    includeRetired: true,
    version: 4,
    ownerUserId: "designer-1",
    form,
    ...over
  };
}

test("the cache key is the PAIR, so the two lists can never share a record", () => {
  expect(questionnaireCacheKey("q1", true)).toBe("q1::all");
  expect(questionnaireCacheKey("q1", false)).toBe("q1::active");
  expect(questionnaireCacheKey("q1", true)).not.toBe(questionnaireCacheKey("q1", false));
});

test("a copy is served to the account that took it and to no other", () => {
  expect(cacheRecordIsReadable(cachedForm(), "designer-1")).toBe(true);
  expect(cacheRecordIsReadable(cachedForm(), "designer-2")).toBe(false);
  expect(cacheRecordIsReadable(cachedForm({ ownerUserId: null }), "designer-1")).toBe(false);
  expect(cacheRecordIsReadable(cachedForm(), null)).toBe(false);
});

test("a record from a future build is ignored rather than half-decoded", () => {
  expect(cacheRecordIsReadable(cachedForm({ schemaVersion: QUESTIONNAIRE_FORM_CACHE_VERSION + 1 }), "designer-1")).toBe(
    false
  );
  expect(cacheRecordIsReadable(cachedForm({ form: { id: "q1", version: 4 } as unknown as QForm }), "designer-1")).toBe(
    false
  );
  expect(cacheRecordIsReadable(null, "designer-1")).toBe(false);
  expect(cacheRecordIsReadable(undefined, "designer-1")).toBe(false);
});
