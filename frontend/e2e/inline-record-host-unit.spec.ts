import { expect, test } from "@playwright/test";

import { inlineSeed } from "@/components/designworkshop/StageReferenceField";
import type { DwEntity, DwField } from "@/lib/designWorkshops";

function field(overrides: Partial<DwField> & { key: string }): DwField {
  return { label: overrides.key, type: "REF", tier: "BASIC", required: false, ...overrides } as DwField;
}

const EXISTING_PRODUCT: DwEntity = {
  key: "existingProduct",
  name: "DwExistingProduct",
  cardinality: "COLLECTION",
  title: "Existing products",
  description: "",
  parent: "",
  labelField: "name",
  fields: [
    field({ key: "artisanRef", refModel: "Artisan", refScope: "WORKSHOP" }),
    field({ key: "productRef", refModel: "ProductDocumentation", refScope: "WORKSHOP", refFilterBy: "artisanRef" }),
    field({ key: "artisanName", type: "TEXT" })
  ]
};

const PROTOTYPE: DwEntity = {
  key: "prototype",
  name: "DwPrototype",
  cardinality: "COLLECTION",
  title: "Prototypes",
  description: "",
  parent: "",
  labelField: "name",
  fields: [
    field({ key: "artisanRef", refModel: "DwParticipant", refScope: "ALL" }),
    field({ key: "productRef", refModel: "ProductDocumentation", refScope: "WORKSHOP", refFilterBy: "artisanRef" }),
    field({ key: "productName", type: "TEXT" })
  ]
};

const productRefOf = (entity: DwEntity) => entity.fields.find((f) => f.key === "productRef") as DwField;

test("a product created from stage 13's roster cascade is NOT seeded with the participant id", () => {
  const seed = inlineSeed({
    entity: PROTOTYPE,
    field: productRefOf(PROTOTYPE),
    row: { artisanRef: "dwentry_participant_7" },
    filterValue: "dwentry_participant_7",
    linkedWorkshopId: null
  });
  expect(seed.artisanId).toBeUndefined();
  expect(seed.artisanName).toBeUndefined();
});

test("nothing is guessed when the design workshop has no linked workshop", () => {
  const seed = inlineSeed({
    entity: EXISTING_PRODUCT,
    field: productRefOf(EXISTING_PRODUCT),
    row: { artisanRef: "artisan_kamla", artisanName: "Kamla Devi" },
    filterValue: "artisan_kamla",
    linkedWorkshopId: null
  });
  expect(seed.workshopId).toBeUndefined();
  expect(Object.keys(seed).sort()).toEqual(["artisanId", "artisanName"]);
});
