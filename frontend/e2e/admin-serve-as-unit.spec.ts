import { expect, test } from "@playwright/test";

import {
  ASSISTANT_DIRECTOR_HOLDER_ROLES,
  INSPECTION_HOLDER_ROLES,
  REGIONAL_DIRECTOR_HOLDER_ROLES,
  ROLES_BY_RANK,
  canAccessRoute,
  canAssignWorkshopOversight,
  canReadWorkshopOversight,
  isAdmin,
  oversightPostsUserMayHold
} from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const user = (role: UserRole, id = "u-reader"): User =>
  ({ id, email: `${id}@example.org`, name: id, role }) as User;

const PLATFORM_ADMINS = ROLES_BY_RANK.filter((role) => isAdmin(user(role)));

const ADMINISTERING: UserRole[] = ["MINISTRY_ADMIN", ...PLATFORM_ADMINS];

const holders = (tier: UserRole): Set<UserRole> => new Set<UserRole>([tier, ...ADMINISTERING]);

const MAY_INSPECT = holders("INSPECTOR");
const MAY_BE_ASSISTANT_DIRECTOR = holders("ASSISTANT_DIRECTOR");
const MAY_BE_REGIONAL_DIRECTOR = holders("REGIONAL_DIRECTOR");
const MAY_SUPERVISE = new Set<UserRole>([...MAY_BE_ASSISTANT_DIRECTOR, ...MAY_BE_REGIONAL_DIRECTOR]);

test.describe("who may be appointed to a post", () => {
  test("each holder set is its own tier plus the three administering tiers, and nothing else", () => {
    expect(PLATFORM_ADMINS).toHaveLength(2);
    expect(new Set(INSPECTION_HOLDER_ROLES)).toEqual(MAY_INSPECT);
    expect(new Set(ASSISTANT_DIRECTOR_HOLDER_ROLES)).toEqual(MAY_BE_ASSISTANT_DIRECTOR);
    expect(new Set(REGIONAL_DIRECTOR_HOLDER_ROLES)).toEqual(MAY_BE_REGIONAL_DIRECTOR);
    for (const role of ROLES_BY_RANK) {
      expect(canAssignWorkshopOversight(user(role)), role).toBe(ADMINISTERING.includes(role));
    }
  });

  test("each post's slot takes its own tier and never the other post's", () => {
    expect(MAY_BE_ASSISTANT_DIRECTOR.has("REGIONAL_DIRECTOR")).toBe(false);
    expect(MAY_BE_REGIONAL_DIRECTOR.has("ASSISTANT_DIRECTOR")).toBe(false);
    for (const role of ROLES_BY_RANK) {
      const expected = (["ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR"] as const).filter((post) =>
        (post === "ASSISTANT_DIRECTOR" ? MAY_BE_ASSISTANT_DIRECTOR : MAY_BE_REGIONAL_DIRECTOR).has(role)
      );
      expect(oversightPostsUserMayHold(user(role)), role).toEqual(expected);
    }
    expect(oversightPostsUserMayHold(null)).toEqual([]);
  });
});

test.describe("the two read surfaces open to every possible holder", () => {
  test("Workshops I monitor opens for whoever may be named in either post — admins included", () => {
    for (const role of ROLES_BY_RANK) {
      const expected = MAY_SUPERVISE.has(role);
      expect(canReadWorkshopOversight(user(role)), role).toBe(expected);
      expect(canAccessRoute(user(role), "/officers/monitored"), role).toBe(expected);
      expect(canAccessRoute(user(role), "/officers/monitored/w1"), role).toBe(expected);
    }
  });
});
