import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import {
  WORKSHOP_TYPE_FLOOR,
  openingTypeKey,
  storedRoutingOf,
  typeOptionsFor
} from "@/components/forms/WorkshopPicker";
import { WORKSHOP_KIND_FLOOR } from "@/lib/designWorkshops";
import { DESIGN_PROTOTYPE_WORKSHOP_TYPE_KEY, type WorkshopTypeOption } from "@/lib/workshopTypes";

const ROOT = join(__dirname, "..");
const read = (...parts: string[]) => readFileSync(join(ROOT, ...parts), "utf8").replace(/\r\n/g, "\n");

const PICKER = ["components", "forms", "WorkshopPicker.tsx"];

const RECORD_FORMS = [
  "components/forms/ArtisanForm.tsx",
  "components/forms/ProcessForm.tsx",
  "components/forms/ProductForm.tsx",
  "components/forms/ToolForm.tsx"
];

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

test("a new record opens on Design & Prototype for an account that runs design workshops", () => {
  const key = openingTypeKey({ types: SEEDED, storedRouting: null, preferDesignWorkshops: true });
  expect(routingOf(SEEDED, key), "a designer's new record must open on the design-workshop list").toBe(true);
  expect(key).toBe(DESIGN_PROTOTYPE_WORKSHOP_TYPE_KEY);
});

test("a new record opens on the administrator's first type for everybody else", () => {
  const key = openingTypeKey({ types: SEEDED, storedRouting: null, preferDesignWorkshops: false });
  expect(key).toBe(SEEDED[0].key);
});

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

test("a retired type is otherwise absent from the box", () => {
  const types = deactivate("SKILL_UPGRADATION");
  const drawn = typeOptionsFor(types, DESIGN_PROTOTYPE_WORKSHOP_TYPE_KEY).map((option) => option.value);
  expect(drawn).not.toContain("SKILL_UPGRADATION");
  expect(drawn).toHaveLength(5);
});

test("a record naming neither workshop has no stored routing, so R5 survives", () => {
  expect(storedRoutingOf(null, null)).toBeNull();
  expect(storedRoutingOf(undefined, undefined)).toBeNull();
  expect(storedRoutingOf("w-1", null)).toBe(false);
  expect(storedRoutingOf(null, "dw-1")).toBe(true);
  expect(storedRoutingOf("w-1", "dw-1")).toBe(true);
});

test("the built-in floor carries the seeded vocabulary, with exactly one design-workshop type", () => {
  expect(WORKSHOP_TYPE_FLOOR.map((type) => type.key)).toEqual(WORKSHOP_KIND_FLOOR.map((option) => option.value));
  const routed = WORKSHOP_TYPE_FLOOR.filter((type) => type.routesToDesignWorkshop);
  expect(
    routed.map((type) => type.key),
    "the floor must offer the design-workshop branch: a browser that has never reached " +
      "/workshop-types is the one most likely to belong to a designer in the field"
  ).toEqual([DESIGN_PROTOTYPE_WORKSHOP_TYPE_KEY]);
  expect(WORKSHOP_TYPE_FLOOR.every((type) => type.isActive)).toBe(true);
});

test("the control says whether the types came off the server", () => {
  const source = read(...PICKER);
  expect(source).toContain("view.typesServed");
  expect(source).toContain("These are the standard types of workshop");
  expect(source.match(/It is not saved on this record|are not saved on this record/g)?.length ?? 0).toBeGreaterThanOrEqual(2);
});

test("the late-submission gate is still called by every form, and still guards the save", () => {
  for (const rel of RECORD_FORMS) {
    expect(read(rel), `${rel} saves without awaiting the late-submission confirmation`).toContain(
      "workshop.confirmSubmission()"
    );
  }
  const source = read(...PICKER);
  expect(source).toContain("routesToDesignWorkshop ? Promise.resolve(true) : fieldConfirmSubmission()");
});
