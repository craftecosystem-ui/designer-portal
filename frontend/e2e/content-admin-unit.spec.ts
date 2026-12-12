import { expect, test } from "@playwright/test";

import { CONTENT_ADMIN_ROLES, ROLE_RANK, isAdmin, isContentAdmin, mayDeleteQuestionnaire } from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

function user(role: UserRole): User {
  return { id: "u1", email: "someone@example.org", name: "Someone", role };
}

const CONTENT_ADMINS: UserRole[] = ["MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"];

test("the content admins are exactly the three admin tiers, and isAdmin is not widened", () => {
  expect([...CONTENT_ADMIN_ROLES].sort()).toEqual([...CONTENT_ADMINS].sort());
  for (const role of Object.keys(ROLE_RANK) as UserRole[]) {
    expect(isContentAdmin(user(role)), role).toBe(CONTENT_ADMINS.includes(role));
  }
  expect(isContentAdmin(null)).toBe(false);
  expect(isAdmin(user("MINISTRY_ADMIN"))).toBe(false);
});

test("a questionnaire form is deleted by its author or a content admin, and nobody else (22 Oct 2026)", () => {
  expect(mayDeleteQuestionnaire({ ...user("DESIGNER"), id: "author" }, "author")).toBe(true);
  for (const role of CONTENT_ADMINS) expect(mayDeleteQuestionnaire(user(role), "author"), role).toBe(true);
  for (const role of Object.keys(ROLE_RANK) as UserRole[]) {
    if (CONTENT_ADMINS.includes(role)) continue;
    expect(mayDeleteQuestionnaire(user(role), "author"), role).toBe(false);
  }
  expect(mayDeleteQuestionnaire(null, "author")).toBe(false);
  expect(mayDeleteQuestionnaire(user("DESIGNER"), null)).toBe(false);
});
