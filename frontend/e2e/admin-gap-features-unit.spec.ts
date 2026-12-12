import { expect, test } from "@playwright/test";

import { ROLES_BY_RANK, canAccessRoute, canManageAnnualPlan, canReadAnnualPlan } from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const user = (role: UserRole): User => ({ id: `u-${role}`, email: "a@b.c", name: role, role }) as User;

test("a Regional Director may open the annual plan, and only a manager may run it", () => {
  for (const role of ROLES_BY_RANK) {
    const expected = role === "REGIONAL_DIRECTOR" || canManageAnnualPlan(user(role));
    expect(canReadAnnualPlan(user(role)), role).toBe(expected);
    expect(canAccessRoute(user(role), "/annual-plan"), role).toBe(expected);
  }
  expect(canManageAnnualPlan(user("REGIONAL_DIRECTOR"))).toBe(false);
  expect(canReadAnnualPlan(user("ASSISTANT_DIRECTOR"))).toBe(false);
  expect(canReadAnnualPlan(null)).toBe(false);
});
