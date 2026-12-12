import { expect, test } from "@playwright/test";

import { NAV_ITEMS } from "@/components/DynamicIslandNav";
import { canAccessRoute, canRunDesignWorkshops, routeGuardFor } from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const user = (role: UserRole): User => ({ id: "u1", email: "a@b.c", name: "A", role } as User);

const ROLES: UserRole[] = [
  "MASTER_ADMIN",
  "ADMIN",
  "MINISTRY_ADMIN",
  "REGIONAL_DIRECTOR",
  "ASSISTANT_DIRECTOR",
  "PROFESSOR",
  "INSPECTOR",
  "DESIGNER",
  "RESEARCHER",
  "FIELD_CONTRIBUTOR",
  "CROWDSOURCE_VOLUNTEER"
];

const OFFERED: Record<UserRole, boolean> = {
  MASTER_ADMIN: true,
  ADMIN: true,
  DESIGNER: true,
  INSPECTOR: false,
  MINISTRY_ADMIN: true,
  REGIONAL_DIRECTOR: true,
  ASSISTANT_DIRECTOR: true,
  PROFESSOR: false,
  RESEARCHER: false,
  FIELD_CONTRIBUTOR: false,
  CROWDSOURCE_VOLUNTEER: false
};

const PINNED = ["/sketches-and-prototypes", "/design-review"] as const;

test.describe("each tile agrees with its nav entry", () => {
  for (const href of PINNED) {
    test(`for every role, the ${href} tile, the menu row and the URL agree`, () => {
      const entry = NAV_ITEMS.find((item) => item.href === href)!;

      const table = ROLES.map((role) => {
        const account = user(role);
        return {
          role,
          tile: canRunDesignWorkshops(account),
          nav: entry.can(account),
          url: canAccessRoute(account, href)
        };
      });

      expect(table).toEqual(
        ROLES.map((role) => ({ role, tile: OFFERED[role], nav: OFFERED[role], url: OFFERED[role] }))
      );

      expect(canAccessRoute(null, href)).toBe(false);
      expect(routeGuardFor(href)?.path).toBe(href);
    });
  }
});
