import { expect, test } from "@playwright/test";

import { newAccountBody, rowOffers } from "@/app/(protected)/users/accountAdmin";
import { ApiError } from "@/lib/api";
import { twoFactorCodeRequired } from "@/lib/passwordChange";
import type { User } from "@/lib/types";

const viewer = { id: "a", role: "ADMIN", email: "a@x.in", name: "A" } as User;
const target = (extra: Partial<User> = {}) =>
  ({ id: "b", role: "RESEARCHER", email: "b@x.in", name: "B", ...extra }) as User;

test("sign out of every device is offered on a managed account, and only by a provisioner", () => {
  expect(rowOffers(viewer, target(), { provision: true, admin: true }).signOutEverywhere).toBe(true);
  expect(rowOffers(viewer, target(), { provision: false, admin: false }).signOutEverywhere).toBe(false);
  expect(rowOffers(viewer, { ...viewer }, { provision: true, admin: true }).signOutEverywhere).toBe(false);
  expect(rowOffers(viewer, target({ role: "ADMIN" }), { provision: true, admin: true }).signOutEverywhere).toBe(false);
  expect(rowOffers(viewer, target({ hasPassword: true, passwordSetAt: null }), { provision: true, admin: true }).passwordLink).toBe(true);
  expect(rowOffers(viewer, target({ hasPassword: false, passwordSetAt: "2026-01-01" }), { provision: true, admin: true }).passwordLink).toBe(false);
});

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
