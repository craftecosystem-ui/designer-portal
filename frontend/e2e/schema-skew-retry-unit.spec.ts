import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import { APP_RUN_ID, blocksRetry, isSchemaRefusal } from "@/lib/offline";

const EXTRA_FORBIDDEN = {
  detail: [
    {
      type: "string_too_short",
      loc: ["body", "password"],
      msg: "String should have at least 8 characters",
      input: "x",
      ctx: { min_length: 8 }
    },
    { type: "extra_forbidden", loc: ["body", "merge"], msg: "Extra inputs are not permitted", input: true }
  ]
};

const PREVIOUS_RUN = "run-that-recorded-the-refusal";

test("a refusal the designer can act on still binds, exactly as before", () => {
  expect(blocksRetry({ permanent: true }), "no skew recorded — only a person can clear it").toBe(true);
  expect(blocksRetry({ permanent: true, skewRun: null }), "an explicit null means the same thing").toBe(true);
});

test("a schema refusal is not re-sent by the run that recorded it", () => {
  expect(blocksRetry({ permanent: true, skewRun: APP_RUN_ID })).toBe(true);
});

test("…and IS re-sent by the next one, which is the whole fix", () => {
  expect(blocksRetry({ permanent: true, skewRun: PREVIOUS_RUN })).toBe(false);
});

test("a body carrying BOTH an unknown key and a bad field is re-attempted", () => {
  expect(isSchemaRefusal(new ApiError(422, "…", EXTRA_FORBIDDEN))).toBe(true);
});
