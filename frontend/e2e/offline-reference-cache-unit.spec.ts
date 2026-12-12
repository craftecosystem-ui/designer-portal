import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import {
  clearedLinkKeys,
  danglingCandidates,
  emptyPickerKeys,
  isDanglingReference,
  UNFILED_BY_CHOICE,
  UNFILED_NO_OPTIONS,
  unfiledLinkReason,
  workshopUnfiledReasons
} from "@/lib/offline";
import {
  DW_CACHEABLE_REFERENCE_MODELS,
  isDwCacheableReferenceModel,
  loadStageReferences,
  REFERENCE_CACHE_VERSION,
  stageReferenceCacheKey,
  stageReferenceCacheOwner,
  stageReferenceRecordIsReadable
} from "@/lib/referenceCache";

test.describe("the stage-picker cache key", () => {

  test("A WORKSHOP-INTERNAL MODEL KEYS UNDER THE WORKSHOP WHATEVER ITS SCOPE SAYS", () => {
    const internal = ["DwParticipant", "DwPrototype", "DwSketch", "DwCostSheet", "DwFinalProduct"];
    for (const model of internal) {
      for (const scope of ["ALL", "", "WORKSHOP", "workshop", null, undefined]) {
        expect(stageReferenceCacheKey(model, scope, "ws-1"), `${model}/${String(scope)}`).toBe(`dw__${model}__ws-1`);
        expect(stageReferenceCacheKey(model, scope, "ws-1")).not.toBe(stageReferenceCacheKey(model, scope, "ws-2"));
      }
      expect(stageReferenceCacheOwner(model, "ALL", "ws-1")).toBe("ws-1");
      expect(isDwCacheableReferenceModel(model)).toBe(true);
    }
  });
});

test.describe("R6 — which models a stage picker may keep a copy of", () => {
  test("the two grant lists are not on the allow-list and cannot be cached", () => {
    expect(isDwCacheableReferenceModel("Workshop")).toBe(false);
    expect(isDwCacheableReferenceModel("DesignWorkshop")).toBe(false);
    expect(DW_CACHEABLE_REFERENCE_MODELS as readonly string[]).not.toContain("Workshop");
    expect(DW_CACHEABLE_REFERENCE_MODELS as readonly string[]).not.toContain("DesignWorkshop");
  });
});

test.describe("the read-through, and the rule it must never break", () => {
  type FakePayload = { options: { id: string }[] };
  const answer = (count: number): FakePayload => ({
    options: Array.from({ length: count }, (_, index) => ({ id: `a${index}` }))
  });
  const isEmpty = (payload: FakePayload) => payload.options.length === 0;

  test("a model that cannot be cached still loads, live, exactly as it always did", async () => {
    const seen: Array<string | null> = [];
    const outcome = await loadStageReferences<FakePayload>({
      workshopId: "ws-1",
      model: "DesignWorkshop",
      scope: "ALL",
      isEmpty,
      fetch: async () => answer(3),
      onPayload: (_payload, cachedAt) => seen.push(cachedAt)
    });
    expect(seen).toEqual([null]);
    expect(outcome.source).toBe("live");
    expect(outcome.cachedAt).toBeNull();
  });

  test("the stored document is refused when it comes from a future build", () => {
    const record = {
      key: stageReferenceCacheKey("Artisan", "ALL", "ws-1"),
      schemaVersion: REFERENCE_CACHE_VERSION,
      model: "Artisan",
      owner: "ALL",
      fetchedAt: "2026-08-22T09:00:00.000Z",
      payload: answer(0)
    };
    expect(stageReferenceRecordIsReadable(record)).toBe(true);
    expect(stageReferenceRecordIsReadable({ ...record, schemaVersion: REFERENCE_CACHE_VERSION + 1 })).toBe(false);
    expect(stageReferenceRecordIsReadable(null)).toBe(false);
  });
});

test.describe("which of the two absences an empty link box is in", () => {
  test("a box that HELD a workshop and does not now is a decision, whatever the list looks like", () => {
    expect(unfiledLinkReason("", "dw-1", false)).toBe(UNFILED_BY_CHOICE);
    expect(unfiledLinkReason("", "dw-1", true)).toBe(UNFILED_BY_CHOICE);
  });

  test("never held one and there was nothing to hold — NOT a decision", () => {
    expect(unfiledLinkReason("", "", false)).toBe(UNFILED_NO_OPTIONS);
  });
});

test.describe("what the replay does with that evidence", () => {
  test("only a DECISION becomes an explicit null on the wire", () => {
    const entry = {
      unfiled: workshopUnfiledReasons({ designWorkshop: UNFILED_BY_CHOICE, workshop: UNFILED_NO_OPTIONS })
    };
    expect(clearedLinkKeys(entry)).toEqual(["designWorkshopId"]);
    expect(emptyPickerKeys(entry)).toEqual(["workshopId"]);
  });

  test("a form that mounted only one picker cannot clear the other", () => {
    expect(workshopUnfiledReasons({ designWorkshop: UNFILED_BY_CHOICE })).toEqual({
      designWorkshopId: UNFILED_BY_CHOICE
    });
  });
});

test.describe("recognising a dangling reference", () => {
  test("a 404 on a create or a correction is one", () => {
    expect(isDanglingReference(new ApiError(404, "Record not found", null))).toBe(true);
  });

  test("a 422 is one only when the server's own words say so", () => {
    expect(isDanglingReference(new ApiError(422, "Workshop not found", null))).toBe(true);
    expect(isDanglingReference(new ApiError(422, "productName must not be blank", null))).toBe(false);
  });
});

test.describe("which id could be the missing one", () => {
  test("the candidates come back in REFERENCE_FIELD_NOUNS order", () => {
    const body = JSON.stringify({ name: "Ram", workshopId: "w1", designWorkshopId: "d1", artisanId: "a1" });
    expect(danglingCandidates(body)).toEqual(["designWorkshopId", "workshopId", "artisanId"]);
  });
});
