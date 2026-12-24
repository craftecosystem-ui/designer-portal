import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import { providerConfirmationRequired } from "@/lib/passwordChange";
import { CONFIRM_PROVIDER_HEADER } from "@/lib/signIn";

test("a first password needs a fresh provider sign-in, and a refused one is asked for again", () => {
  const named = new Headers({ [CONFIRM_PROVIDER_HEADER]: "MICROSOFT" });
  expect(providerConfirmationRequired(new ApiError(400, "Confirm it's you", null, named))).toBe("MICROSOFT");
  expect(providerConfirmationRequired(new ApiError(400, "Confirm it's you", null))).toBe(null);
  expect(providerConfirmationRequired(new ApiError(401, "x", null, named))).toBe(null);
  expect(providerConfirmationRequired(new ApiError(400, "x", null, new Headers({ [CONFIRM_PROVIDER_HEADER]: "ELSEWHERE" })))).toBe(null);
});
