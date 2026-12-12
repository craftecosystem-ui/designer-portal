import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { mustChangePassword } from "@/lib/signIn";
import type { User } from "@/lib/types";

const at = (...parts: string[]) => join(__dirname, "..", ...parts);
const read = (...parts: string[]) => readFileSync(at(...parts), "utf8");

const APP_SHELL = read("components", "AppShell.tsx");
const GATE = read("components", "FirstPasswordGate.tsx");
const LOGIN = read("app", "login", "page.tsx");

const gateAt = APP_SHELL.indexOf("if (mustChangePassword(user)) {");

test("it reads the flag through the shared function and never off the field", () => {
  expect(APP_SHELL).not.toMatch(/user\.mustChangePassword/);
});

test("above the route guards and above admin view, not beside them", () => {
  const guardAt = APP_SHELL.indexOf("const guard = routeGuardFor(pathname);");
  const adminAt = APP_SHELL.indexOf("const chromeSettling =");
  expect(guardAt, "the route guard decision was located").toBeGreaterThan(-1);
  expect(adminAt, "the admin-view decision was located").toBeGreaterThan(-1);
  expect(gateAt).toBeLessThan(guardAt);
  expect(gateAt).toBeLessThan(adminAt);
});

test("and not for a visitor who is not signed in at all", () => {
  const signedOutAt = APP_SHELL.indexOf("if (!user) return null;");
  expect(signedOutAt, "the signed-out return was located").toBeGreaterThan(-1);
  expect(signedOutAt).toBeLessThan(gateAt);
  expect(mustChangePassword(null)).toBe(false);
  expect(mustChangePassword({ id: "u1", role: "DESIGNER" } as User)).toBe(false);
});

test("the form is a component both screens import, not a copy in each", () => {
  expect(GATE).toMatch(/export function FirstPasswordGate\(/);
  expect(LOGIN).toMatch(/import \{ FirstPasswordGate \} from "@\/components\/FirstPasswordGate"/);
  expect(APP_SHELL).toMatch(/import \{ FirstPasswordGate \} from "@\/components\/FirstPasswordGate"/);
  expect(LOGIN, "and no local declaration is left behind").not.toMatch(/function FirstPasswordGate\(/);
});

test("the protected host mints no password vocabulary of its own", () => {
  const imports = /import \{[^}]*\} from "@\/lib\/signIn";/.exec(APP_SHELL)?.[0] ?? "";
  expect(imports, "the signIn import was located").toContain("mustChangePassword");
  expect(imports, "and nothing else from it").not.toContain("changeOwnPassword");
  expect(imports).not.toContain("MIN_PASSWORD_LENGTH");
  expect(imports).not.toContain("passwordRuleLine");
  expect(APP_SHELL, "the host renders no password boxes of its own").not.toContain('type="password"');
});

test("the protected host asks for the current password, because it never saw one", () => {
  expect(APP_SHELL).toMatch(/currentPassword=""/);
  expect(GATE).toMatch(/const askCurrent = currentPassword\.length === 0 \|\| currentRefusals > 0;/);
});

test("a refused current password does not cost the protected host its session", () => {
  expect(GATE).toContain("if (currentPasswordRefused(err)) {");
  expect(GATE).toMatch(/import \{[^}]*currentPasswordRefused[^}]*\} from "@\/lib\/passwordChange"/);
});
