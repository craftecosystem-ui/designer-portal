import { expect, test } from "@playwright/test";
import {
  DESIGN_WORKSHOP_DESTINATIONS,
  inspectionIsReadOnly,
  inspectionMayOpen
} from "@/lib/designWorkshopInspections";
import {
  canAccessRoute,
  canInspectDesignWorkshops
} from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const PATH = "/design-workshop-inspections";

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
