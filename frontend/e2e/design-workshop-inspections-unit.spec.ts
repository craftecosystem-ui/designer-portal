import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";
import {
  DESIGN_WORKSHOP_DESTINATIONS,
  ELIGIBLE_INSPECTOR_SEARCH_MAX,
  inspectionIsReadOnly,
  inspectionMayOpen,
  MAX_DESIGN_WORKSHOP_INSPECTORS
} from "@/lib/designWorkshopInspections";
import {
  canAccessRoute,
  canInspectDesignWorkshops,
  isInspectorTier
} from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const PATH = "/design-workshop-inspections";

const INSPECTORS_PY = readFileSync(
  join(__dirname, "..", "..", "backend", "app", "services", "design_workshop_inspectors.py"),
  "utf8"
);

const INSPECTIONS_ROUTES_PY = readFileSync(
  join(__dirname, "..", "..", "backend", "app", "api", "routes", "design_workshop_inspections.py"),
  "utf8"
);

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

const user = (role: UserRole): User => ({ id: "u1", email: "a@b.c", name: "A", role } as User);

const MAY_BE_APPOINTED: UserRole[] = ["MASTER_ADMIN", "ADMIN", "MINISTRY_ADMIN", "INSPECTOR"];

test.describe("who may open the inspection surface", () => {
  test("whoever may be appointed to inspect may, and nobody else may", () => {
    for (const role of ROLES) {
      expect(canInspectDesignWorkshops(user(role)), `${role} and the inspection surface`).toBe(
        MAY_BE_APPOINTED.includes(role)
      );
    }
    expect(canInspectDesignWorkshops(null)).toBe(false);
    expect(canInspectDesignWorkshops(undefined)).toBe(false);
  });

  test("the route guard refuses everyone the predicate refuses, and nested paths too", () => {
    for (const role of ROLES) {
      const admitted = MAY_BE_APPOINTED.includes(role);
      expect(canAccessRoute(user(role), PATH), `${role} and ${PATH}`).toBe(admitted);
      expect(canAccessRoute(user(role), `${PATH}/dw_1`), `${role} and a workshop under it`).toBe(admitted);
    }
    expect(canAccessRoute(null, PATH)).toBe(false);
  });
});

test.describe("readOnly suppresses every write affordance", () => {
  test("the flag is honoured, and its ABSENCE fails closed", () => {
    expect(inspectionIsReadOnly({ readOnly: true })).toBe(true);
    expect(inspectionIsReadOnly({})).toBe(true);
    expect(inspectionIsReadOnly(null)).toBe(true);
    expect(inspectionIsReadOnly(undefined)).toBe(true);
    expect(inspectionIsReadOnly({ readOnly: false })).toBe(false);
  });

  test("every destination of the workshop hub is refused on a read", () => {
    expect(DESIGN_WORKSHOP_DESTINATIONS.length).toBeGreaterThan(0);
    expect(DESIGN_WORKSHOP_DESTINATIONS).toContain("stages");
    for (const destination of DESIGN_WORKSHOP_DESTINATIONS) {
      expect(inspectionMayOpen(destination, { readOnly: true }), destination).toBe(false);
      expect(inspectionMayOpen(destination, {}), `${destination} with no flag`).toBe(false);
      expect(inspectionMayOpen(destination, null), `${destination} with no payload`).toBe(false);
    }
  });

  test("and none of them is refused for a reason other than the read", () => {
    for (const destination of DESIGN_WORKSHOP_DESTINATIONS) {
      expect(inspectionMayOpen(destination, { readOnly: false }), destination).toBe(true);
    }
  });
});

test.describe("the caps and the search length mirror the server", () => {
  test("MAX_DESIGN_WORKSHOP_INSPECTORS is the server's number, read off disk", () => {
    const match = INSPECTORS_PY.match(/^MAX_DESIGN_WORKSHOP_INSPECTORS\s*=\s*(\d+)/m);
    expect(match, "MAX_DESIGN_WORKSHOP_INSPECTORS not found in the service module").toBeTruthy();
    expect(MAX_DESIGN_WORKSHOP_INSPECTORS).toBe(Number(match![1]));
  });

  test("the search box caps itself at the length the endpoints accept", () => {
    const lengths = [...INSPECTIONS_ROUTES_PY.matchAll(/max_length=(\d+)/g)].map((m) => Number(m[1]));
    expect(lengths.length, "no max_length found on the inspection routes").toBeGreaterThan(0);
    for (const declared of lengths) expect(ELIGIBLE_INSPECTOR_SEARCH_MAX).toBe(declared);
  });

  test("the TIER is one role on both sides, and this client's tier predicate holds the same one", () => {
    const match = INSPECTORS_PY.match(/^INSPECTION_ROLES\s*=\s*frozenset\(\{([^}]*)\}\)/m);
    expect(match, "INSPECTION_ROLES not found in the service module").toBeTruthy();
    const declared = [...match![1].matchAll(/"([A-Z_]+)"/g)].map((m) => m[1]).sort();
    expect(declared).toEqual(["INSPECTOR"]);
    expect(ROLES.filter((role) => isInspectorTier(user(role))).sort()).toEqual(declared);
  });
});
