import { expect, test } from "@playwright/test";

import { AWAITING_APPROVAL_BADGE_HREF, MINISTRY_DESK, ministryDeskFor } from "@/components/dashboard/ministryDesk";
import {
  APPROVAL_AUTHORITY_ROLES,
  MINISTRY_DESK_ROLES,
  canApproveDesignWorkshops,
  ROLES_BY_RANK,
  canAccessRoute,
  canSeeMinistryDesk
} from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const user = (role: UserRole): User => ({ id: `u-${role}`, email: "a@b.c", name: role, role }) as User;

const AUDIENCE: UserRole[] = ["ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "MINISTRY_ADMIN", "MASTER_ADMIN"];

test("the desk is offered to exactly four tiers, and the literal says the same", () => {
  const offered = ROLES_BY_RANK.filter((role) => canSeeMinistryDesk(user(role)));
  expect([...offered].sort()).toEqual([...AUDIENCE].sort());
  expect([...MINISTRY_DESK_ROLES].sort()).toEqual([...AUDIENCE].sort());
});

test("a row is offered exactly when the route guard would admit it — every tier, every row", () => {
  for (const role of ROLES_BY_RANK) {
    const u = user(role);
    const open = new Set(ministryDeskFor(u).map((destination) => destination.href));
    for (const destination of MINISTRY_DESK) {
      expect(
        open.has(destination.href),
        `${role} · ${destination.href}: the card and ROUTE_GUARDS disagree`
      ).toBe(canAccessRoute(u, destination.href));
    }
  }
});

test("the desk ends with the sign-off, and the sign-off row, nav entry, deck card and guard share one predicate", () => {
  const last = MINISTRY_DESK[MINISTRY_DESK.length - 1];
  expect(last.href).toBe("/design-workshop-approvals");
  expect(last.label).toBe("Reports to approve");
  expect(last.can).toBe(canApproveDesignWorkshops);
  expect(AWAITING_APPROVAL_BADGE_HREF).toBe(last.href);
  for (const role of ROLES_BY_RANK) {
    expect(canAccessRoute(user(role), last.href), role).toBe(canApproveDesignWorkshops(user(role)));
  }
  expect([...APPROVAL_AUTHORITY_ROLES].sort()).toEqual(["MASTER_ADMIN", "MINISTRY_ADMIN"]);
});
