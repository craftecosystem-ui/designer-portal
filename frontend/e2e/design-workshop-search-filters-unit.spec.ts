import { expect, test } from "@playwright/test";

import {
  DESIGN_WORKSHOP_TYPE,
  EMPTY_SEARCH_FILTERS,
  SEARCH_RECORD_TYPES,
  searchFilterParams
} from "@/components/search/SearchFilters";
import {
  DESIGN_WORKSHOP_DATA_EXPORT_ROLES,
  DESIGN_WORKSHOP_DATA_VIEW_ROLES,
  canExportDesignWorkshopData,
  canViewDesignWorkshopData
} from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";
import { UNIFIED_TYPES } from "@/lib/unifiedSearch";

function asUser(role: UserRole): User {
  return {
    id: "u1",
    name: "Test",
    email: "test@example.com",
    role,
    createdAt: new Date().toISOString()
  } as User;
}

const EVERY_ROLE: UserRole[] = [
  "CROWDSOURCE_VOLUNTEER",
  "FIELD_CONTRIBUTOR",
  "RESEARCHER",
  "DESIGNER",
  "INSPECTOR",
  "PROFESSOR",
  "ASSISTANT_DIRECTOR",
  "REGIONAL_DIRECTOR",
  "MINISTRY_ADMIN",
  "ADMIN",
  "MASTER_ADMIN"
];

test("the three filters reach the request", () => {
  const params = searchFilterParams({
    ...EMPTY_SEARCH_FILTERS,
    craftId: "c1",
    artisanId: "a1",
    mediaType: "IMAGE"
  });
  expect(params.craftId).toBe("c1");
  expect(params.artisanId).toBe("a1");
  expect(params.mediaType).toBe("IMAGE");
});

test("viewing design-workshop data is professor and above, which since 2026-09-13 includes the three directorate tiers", () => {
  for (const role of EVERY_ROLE) {
    const expected = [
      "PROFESSOR",
      "ASSISTANT_DIRECTOR",
      "REGIONAL_DIRECTOR",
      "MINISTRY_ADMIN",
      "ADMIN",
      "MASTER_ADMIN"
    ].includes(role);
    expect(canViewDesignWorkshopData(asUser(role)), role).toBe(expected);
  }
  expect(canViewDesignWorkshopData(null)).toBe(false);
});

test("exporting it is admin and master admin, and is strictly narrower", () => {
  for (const role of EVERY_ROLE) {
    const expected = ["ADMIN", "MASTER_ADMIN"].includes(role);
    expect(canExportDesignWorkshopData(asUser(role)), role).toBe(expected);
  }
  expect(canViewDesignWorkshopData(asUser("PROFESSOR"))).toBe(true);
  expect(canExportDesignWorkshopData(asUser("PROFESSOR"))).toBe(false);
  for (const role of DESIGN_WORKSHOP_DATA_EXPORT_ROLES) {
    expect(DESIGN_WORKSHOP_DATA_VIEW_ROLES).toContain(role);
  }
  expect(DESIGN_WORKSHOP_DATA_EXPORT_ROLES.length).toBeLessThan(DESIGN_WORKSHOP_DATA_VIEW_ROLES.length);
});

test("every filter bucket is a unified search type, so the type filter reaches /search/unified unchanged", () => {
  for (const type of SEARCH_RECORD_TYPES) expect(UNIFIED_TYPES).toContain(type);
  expect(searchFilterParams({ ...EMPTY_SEARCH_FILTERS, types: [DESIGN_WORKSHOP_TYPE, "artisans"] }).types).toBe(
    "artisans,designWorkshops"
  );
});
