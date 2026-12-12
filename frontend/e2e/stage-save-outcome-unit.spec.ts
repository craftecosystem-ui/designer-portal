import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import {
  localWriteDecision,
  stageRefusalResult
} from "@/lib/stageSaveOutcome";

test("a refused local write keeps the retry armed, keeps the amber chip lit, and says so out loud", () => {
  expect(localWriteDecision(null)).toEqual({ bank: false, retry: true, pending: true, failed: true });
});

const SUBMIT_REFUSAL = {
  detail: {
    stageKey: "CLUSTER_CRAFT_BACKGROUND",
    saved: 2,
    created: 1,
    updated: 1,
    removed: 3,
    errors: {
      clusterBackground: { giDetails: "This field is required." },
      "tool[1]": { name: "This field is required." }
    },
    droppedKeys: [],
    droppedCustomKeys: [],
    completeness: null,
    customSchemaVersion: "v7",
    message: "Some required fields are missing"
  }
};

test("a submit 422 yields the whole result, so the per-field map reaches the boxes", () => {
  const result = stageRefusalResult(new ApiError(422, "Some required fields are missing", SUBMIT_REFUSAL));
  expect(result).not.toBeNull();
  expect(Object.keys(result!.errors)).toEqual(["clusterBackground", "tool[1]"]);
  expect(result!.errors["tool[1]"].name).toBe("This field is required.");
});

test("a 422 whose detail is a bare STRING is refused — that is the schema-skew shape, not a save result", () => {
  expect(stageRefusalResult(new ApiError(422, "…", { detail: "Extra inputs are not permitted" }))).toBeNull();
});
