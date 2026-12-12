import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import { FIRST_PASSWORD_NOTE, canSetFirstPassword, hasOwnPassword, providerConfirmationRequired } from "@/lib/passwordChange";
import { CONFIRM_PROVIDER_HEADER } from "@/lib/signIn";

test("it is offered to an account with a password of its own, and to no other", () => {
  expect(hasOwnPassword({ passwordSetAt: "2026-10-01T09:30:00.000Z" })).toBe(true);
  expect(hasOwnPassword({ passwordSetAt: null })).toBe(false);
  expect(hasOwnPassword({})).toBe(false);
  expect(hasOwnPassword(null)).toBe(false);
  expect(hasOwnPassword(undefined)).toBe(false);
});

test("an account with no password is offered SET a password, and the server's own answer wins", () => {
  expect(hasOwnPassword({ hasPassword: false, passwordSetAt: "2026-10-01T09:30:00.000Z" })).toBe(false);
  expect(hasOwnPassword({ hasPassword: true, passwordSetAt: null })).toBe(true);
  expect(canSetFirstPassword({ hasPassword: false })).toBe(true);
  expect(canSetFirstPassword({ passwordSetAt: null })).toBe(true);
  expect(canSetFirstPassword({ hasPassword: true })).toBe(false);
  expect(canSetFirstPassword(null)).toBe(false);
  expect(FIRST_PASSWORD_NOTE).toMatch(/or the way you sign in now/);
});

test("a first password needs a fresh provider sign-in, and a refused one is asked for again", () => {
  const named = new Headers({ [CONFIRM_PROVIDER_HEADER]: "MICROSOFT" });
  expect(providerConfirmationRequired(new ApiError(400, "Confirm it's you", null, named))).toBe("MICROSOFT");
  expect(providerConfirmationRequired(new ApiError(400, "Confirm it's you", null))).toBe(null);
  expect(providerConfirmationRequired(new ApiError(401, "x", null, named))).toBe(null);
  expect(providerConfirmationRequired(new ApiError(400, "x", null, new Headers({ [CONFIRM_PROVIDER_HEADER]: "ELSEWHERE" })))).toBe(null);
});
