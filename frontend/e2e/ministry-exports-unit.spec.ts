import { expect, test } from "@playwright/test";

import { ministryExportsEnabled } from "@/lib/ministryExports";
import { MINISTRY_EXPORT_ROLES, OVERSIGHT_ASSIGNER_ROLES, canManageMinistryExports } from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const user = (role: UserRole, features?: Record<string, unknown>) =>
  ({ id: "u1", email: "u@example.org", name: "U", role, features }) as unknown as User;

test("only the whole-estate tiers manage the packs", () => {
  expect([...MINISTRY_EXPORT_ROLES].sort()).toEqual([...OVERSIGHT_ASSIGNER_ROLES].sort());
  for (const role of ["MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"] as UserRole[]) {
    expect(canManageMinistryExports(user(role))).toBe(true);
  }
  for (const role of ["ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "PROFESSOR", "DESIGNER"] as UserRole[]) {
    expect(canManageMinistryExports(user(role))).toBe(false);
  }
});

test("the feature reads off the session payload and is off by absence", () => {
  expect(ministryExportsEnabled(user("ADMIN"))).toBe(false);
  expect(ministryExportsEnabled(user("ADMIN", { ministryExports: false }))).toBe(false);
  expect(ministryExportsEnabled(user("ADMIN", { ministryExports: true }))).toBe(true);
  expect(ministryExportsEnabled(null)).toBe(false);
});
