import { expect, test } from "@playwright/test";

import {
  hydrateFromReference,
  type DwEntity,
  type DwEntryData,
  type DwField,
  type DwReferenceOption
} from "@/lib/designWorkshops";

function field(key: string, type: DwField["type"], extra: Partial<DwField> = {}): DwField {
  return { key, label: key, type, tier: "BASIC", required: false, ...extra };
}

const PARTICIPANT: DwEntity = {
  key: "participant",
  name: "DwParticipant",
  cardinality: "COLLECTION",
  title: "Participants",
  description: "",
  parent: "",
  labelField: "name",
  fields: [
    field("artisanRef", "REF", { refModel: "Artisan" }),
    field("name", "TEXT"),
    field("localName", "TEXT"),
    field("village", "TEXT"),
    field("specialisation", "TEXT"),
    field("experienceYears", "INT"),
    field("photo", "IMAGE")
  ]
};

const ARTISAN_REF = PARTICIPANT.fields[0];

const EXISTING_PRODUCT: DwEntity = {
  key: "existingProduct",
  name: "DwExistingProduct",
  cardinality: "COLLECTION",
  title: "Existing products",
  description: "",
  parent: "",
  labelField: "name",
  fields: [
    field("artisanRef", "REF", { refModel: "Artisan" }),
    field("productRef", "REF", { refModel: "Product", refFilterBy: "artisanRef" }),
    field("artisanName", "TEXT"),
    field("name", "TEXT"),
    field("category", "TEXT"),
    field("productPhotos", "IMAGE_LIST")
  ]
};

const PRODUCT_REF = EXISTING_PRODUCT.fields[1];

function option(id: string, data: Record<string, unknown>): DwReferenceOption {
  return { id, label: id, sublabel: "", data };
}

const SUSHILA = option("artisan-1", {
  name: "Sushila Meher",
  localName: "ସୁଶୀଳା ମେହେର",
  village: "Barpali",
  specialisation: "Bandha tie-dye",
  experienceYears: 22,
  photo: "media-77"
});

test("a chosen artisan fills the boxes the mapping names, and only those", () => {
  const patch = hydrateFromReference(PARTICIPANT, ARTISAN_REF, SUSHILA, {}, "");

  expect(patch).toEqual({
    name: "Sushila Meher",
    localName: "ସୁଶୀଳା ମେହେର",
    village: "Barpali",
    specialisation: "Bandha tie-dye",
    experienceYears: 22,
    photo: "media-77"
  });
  expect(patch).not.toHaveProperty("artisanRef");
});

test("a box the designer already filled is left exactly as they left it", () => {
  const row: DwEntryData = { name: "Sushila Meher (Sushi)", village: "" };
  const patch = hydrateFromReference(PARTICIPANT, ARTISAN_REF, SUSHILA, row, "");

  expect(patch).not.toHaveProperty("name");
  expect(patch.village).toBe("Barpali");
});

test("re-choosing the SAME artisan changes nothing that was edited afterwards", () => {
  const row: DwEntryData = { name: "Sushila Meher (Sushi)" };
  const patch = hydrateFromReference(PARTICIPANT, ARTISAN_REF, SUSHILA, row, SUSHILA.id);
  expect(patch).not.toHaveProperty("name");
});

test("a list is seeded when empty and never replaced, even on a changed record", () => {
  const first = option("product-1", { name: "Sambalpuri stole", photo: "media-10" });
  const second = option("product-2", { name: "Bandha runner", photo: "media-20" });

  expect(hydrateFromReference(EXISTING_PRODUCT, PRODUCT_REF, first, {}, "").productPhotos).toEqual([
    "media-10"
  ]);

  const shot: DwEntryData = { productPhotos: ["media-shot-by-the-designer"], name: "Sambalpuri stole" };
  const patch = hydrateFromReference(EXISTING_PRODUCT, PRODUCT_REF, second, shot, first.id);
  expect(patch.name).toBe("Bandha runner");
  expect(patch).not.toHaveProperty("productPhotos");
});

test("a value that is not a string or a number is skipped rather than stringified", () => {
  const odd = option("artisan-3", {
    name: { first: "Sushila", last: "Meher" },
    village: ["Barpali"],
    specialisation: true,
    experienceYears: 22
  });
  expect(hydrateFromReference(PARTICIPANT, ARTISAN_REF, odd, {}, "")).toEqual({ experienceYears: 22 });
});

test("a target the entity does not declare, or has deprecated, is not written", () => {
  const trimmed: DwEntity = {
    ...PARTICIPANT,
    fields: [
      ARTISAN_REF,
      field("name", "TEXT"),
      field("village", "TEXT", { deprecated: true })
    ]
  };
  expect(hydrateFromReference(trimmed, ARTISAN_REF, SUSHILA, {}, "")).toEqual({
    name: "Sushila Meher"
  });
});

const FINAL_PRODUCT: DwEntity = {
  key: "finalProduct",
  name: "DwFinalProduct",
  cardinality: "COLLECTION",
  title: "Final products",
  description: "",
  parent: "",
  labelField: "name",
  fields: [
    field("productCode", "TEXT"),
    field("name", "TEXT"),
    field("prototypeRef", "REF", { refModel: "DwPrototype" }),
    field("finalPhotos", "IMAGE_LIST"),
    field("lengthCm", "DECIMAL"),
    field("widthCm", "DECIMAL"),
    field("heightCm", "DECIMAL"),
    field("weightG", "DECIMAL"),
    field("dimensionsNote", "TEXT"),
    field("materials", "TAGS"),
    field("technique", "TEXT"),
    field("makingProcess", "RICH_TEXT"),
    field("makingTimeDays", "DECIMAL")
  ]
};

const PROTOTYPE_REF = FINAL_PRODUCT.fields[2];

const PROTOTYPE = option("proto-1", {
  name: "Bandha tote, wide gusset",
  materials: ["Cotton", "Jute webbing"],
  lengthCm: 38,
  widthCm: 12,
  heightCm: 34,
  weightG: 420,
  dimensionsNote: "38 x 12 x 34, handle drop 24",
  makingTimeDays: 3.5
});

test("re-pointing at a different prototype rewrites the boxes the last one filled", () => {
  const row: DwEntryData = hydrateFromReference(FINAL_PRODUCT, PROTOTYPE_REF, PROTOTYPE, {}, "");
  const thinner = option("proto-3", { name: "Bandha runner", lengthCm: 120 });
  const patch = hydrateFromReference(FINAL_PRODUCT, PROTOTYPE_REF, thinner, row, "proto-1");

  expect(patch.name).toBe("Bandha runner");
  expect(patch.lengthCm).toBe(120);
  expect(patch.weightG).toBeNull();
  expect(patch.dimensionsNote).toBeNull();
  expect(patch.makingTimeDays).toBeNull();
});
