import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import { isSchemaRefusal } from "@/lib/offline";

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

test("a body carrying BOTH an unknown key and a bad field is re-attempted", () => {
  expect(isSchemaRefusal(new ApiError(422, "…", EXTRA_FORBIDDEN))).toBe(true);
});
