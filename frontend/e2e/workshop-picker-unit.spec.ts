import { expect, test } from "@playwright/test";

import {
  WORKSHOP_TYPE_FLOOR,
  openingTypeKey,
  storedRoutingOf,
  typeOptionsFor
} from "@/components/forms/WorkshopPicker";
import { DESIGN_PROTOTYPE_WORKSHOP_TYPE_KEY, type WorkshopTypeOption } from "@/lib/workshopTypes";

const SEEDED: WorkshopTypeOption[] = [
  { key: "DESIGN_PROTOTYPE_DEVELOPMENT", label: "Design & Prototype Development", sortOrder: 10, routes: true },
  { key: "SKILL_UPGRADATION", label: "Skill Upgradation", sortOrder: 20, routes: false },
  { key: "DESIGN_INTERVENTION", label: "Design Intervention", sortOrder: 30, routes: false },
  { key: "CLUSTER_DEVELOPMENT", label: "Cluster Development", sortOrder: 40, routes: false },
  { key: "EXPOSURE_EXHIBITION", label: "Exposure / Exhibition", sortOrder: 50, routes: false },
  { key: "OTHER", label: "Other", sortOrder: 60, routes: false }
].map((row) => ({
  id: `seed-${row.key}`,
  key: row.key,
  label: row.label,
  sortOrder: row.sortOrder,
  isActive: true,
  routesToDesignWorkshop: row.routes,
  createdAt: null,
  updatedAt: null
}));

const deactivate = (key: string) =>
  SEEDED.map((type) => (type.key === key ? { ...type, isActive: false } : type));

const routingOf = (types: WorkshopTypeOption[], key: string) =>
  types.find((type) => type.key === key)?.routesToDesignWorkshop ?? null;

test("AN EXISTING RECORD KEEPS THE WORKSHOP IT NAMES, even for a designer", () => {
  const key = openingTypeKey({ types: SEEDED, storedRouting: false, preferDesignWorkshops: true });
  expect(routingOf(SEEDED, key), "a record naming a Workshop must open on the ordinary list").toBe(false);
});

test("an existing record filed under a design workshop opens there, whoever opens it", () => {
  const key = openingTypeKey({ types: SEEDED, storedRouting: true, preferDesignWorkshops: false });
  expect(routingOf(SEEDED, key)).toBe(true);
});

test("the type list arriving late cannot move where a filed record saves", () => {
  for (const storedRouting of [true, false]) {
    const onFloor = openingTypeKey({ types: [...WORKSHOP_TYPE_FLOOR], storedRouting, preferDesignWorkshops: true });
    const onServed = openingTypeKey({ types: SEEDED, storedRouting, preferDesignWorkshops: true });
    expect(routingOf([...WORKSHOP_TYPE_FLOOR], onFloor)).toBe(storedRouting);
    expect(routingOf(SEEDED, onServed)).toBe(storedRouting);
  }
});

test("a record still names its programme after an administrator retires the type", () => {
  const types = deactivate(DESIGN_PROTOTYPE_WORKSHOP_TYPE_KEY);
  const key = openingTypeKey({ types, storedRouting: true, preferDesignWorkshops: true });
  expect(key, "a record filed under a design workshop lost its programme when the type was retired").toBe(
    DESIGN_PROTOTYPE_WORKSHOP_TYPE_KEY
  );
  expect(typeOptionsFor(types, key).map((option) => option.value)).toContain(key);
});

test("a record naming neither workshop has no stored routing, so R5 survives", () => {
  expect(storedRoutingOf(null, null)).toBeNull();
  expect(storedRoutingOf(undefined, undefined)).toBeNull();
  expect(storedRoutingOf("w-1", null)).toBe(false);
  expect(storedRoutingOf(null, "dw-1")).toBe(true);
  expect(storedRoutingOf("w-1", "dw-1")).toBe(true);
});
