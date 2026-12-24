import { expect, test } from "@playwright/test";

import { newAccountBody } from "@/app/(protected)/users/accountAdmin";
import { ApiError } from "@/lib/api";
import { twoFactorCodeRequired } from "@/lib/passwordChange";

const FORM = {
  name: "Asha",
  email: "asha@example.org",
  role: "RESEARCHER" as const,
  password: " typed ",
  mustChangePassword: true,
  canManageQuestionnaire: true,
  canDownloadDataset: false
};

test("the body carries only what each sign-in answer needs", () => {
  expect(newAccountBody({ ...FORM, passwordMode: "SET" }, { admin: false })).toEqual({
    name: "Asha",
    email: "asha@example.org",
    role: "RESEARCHER",
    passwordMode: "SET",
    password: " typed ",
    mustChangePassword: true
  });
  expect(newAccountBody({ ...FORM, passwordMode: "GENERATE" }, { admin: false })).toEqual({
    name: "Asha",
    email: "asha@example.org",
    role: "RESEARCHER",
    passwordMode: "GENERATE"
  });
  expect(newAccountBody({ ...FORM, passwordMode: "NONE" }, { admin: false })).toEqual({
    name: "Asha",
    email: "asha@example.org",
    role: "RESEARCHER",
    passwordMode: "NONE"
  });
  expect(newAccountBody({ ...FORM, passwordMode: "NONE", sendPasswordLink: true }, { admin: false }).sendPasswordLink).toBe(true);
  expect("sendPasswordLink" in newAccountBody({ ...FORM, passwordMode: "SET", sendPasswordLink: true }, { admin: false })).toBe(false);
  expect(newAccountBody({ ...FORM, passwordMode: "GENERATE" }, { admin: true }).canManageQuestionnaire).toBe(true);
});

test("a refusal for the two-step code is read off its header, not its words", () => {
  const refused = new ApiError(400, "Enter the code", null, new Headers({ "x-two-factor-required": "1" }));
  expect(twoFactorCodeRequired(refused)).toBe(true);
  expect(twoFactorCodeRequired(new ApiError(400, "Enter the code", null, new Headers()))).toBe(false);
  expect(twoFactorCodeRequired(new ApiError(401, "x", null, new Headers({ "x-two-factor-required": "1" })))).toBe(false);
});
