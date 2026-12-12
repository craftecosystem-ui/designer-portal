import { readFileSync } from "node:fs";
import { join } from "node:path";

import { test, expect } from "@playwright/test";

import { isAdmin } from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const PAGE = join(__dirname, "..", "app", "(protected)", "design-workshops", "page.tsx");
const source = readFileSync(PAGE, "utf8");

function user(role: UserRole): User {
  return { id: "u1", email: "someone@example.org", name: "Someone", role } as User;
}

test("administering who is on a workshop is admin-only, because every viewer route is", () => {
  expect(isAdmin(user("ADMIN"))).toBe(true);
  expect(isAdmin(user("MASTER_ADMIN"))).toBe(true);
  for (const role of [
    "MINISTRY_ADMIN",
    "REGIONAL_DIRECTOR",
    "ASSISTANT_DIRECTOR",
    "DESIGNER",
    "INSPECTOR",
    "PROFESSOR",
    "RESEARCHER",
    "FIELD_CONTRIBUTOR",
    "CROWDSOURCE_VOLUNTEER"
  ] as UserRole[]) {
    expect(`${role} may not administer viewers=${isAdmin(user(role))}`).toBe(`${role} may not administer viewers=false`);
  }
});

test("the viewers panel respects admin view; the delete control on this page does not (2026-10-21)", () => {
  expect(source).toContain("{isAdmin(user) && adminMode ? (");
  expect(source).toContain("{allowDelete ? (");
  expect(source).toContain("const allowDelete = isContentAdmin(user);");
  expect(source).not.toContain("{isAdmin(user) ? (");
});
