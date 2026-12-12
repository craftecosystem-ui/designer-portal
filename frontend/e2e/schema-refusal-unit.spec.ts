import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import { isSchemaRefusal } from "@/lib/offline";

const EXTRA_FORBIDDEN = {
  detail: [
    {
      type: "extra_forbidden",
      loc: ["body", "entries", 0, "totallyUnknownKey"],
      msg: "Extra inputs are not permitted",
      input: true
    }
  ]
};

const FIELD_INVALID = {
  detail: [
    { type: "string_too_long", loc: ["body", "title"], msg: "String should have at most 200 characters" }
  ]
};

test("an unknown key is a schema refusal, not the designer's fault", () => {
  expect(isSchemaRefusal(new ApiError(422, "Extra inputs are not permitted", EXTRA_FORBIDDEN))).toBe(true);
});

test("a field the validator rejected is NOT a schema refusal", () => {
  expect(isSchemaRefusal(new ApiError(422, "String should have at most 200 characters", FIELD_INVALID))).toBe(false);
});
