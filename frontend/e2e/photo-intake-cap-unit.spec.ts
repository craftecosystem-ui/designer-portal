import { expect, test } from "@playwright/test";

import { DW_DEFAULT_MAX_ITEMS, type DwRegistry } from "@/lib/designWorkshops";
import { appendMediaRef, effectiveMaxItems, mediaRefRoom, photoTargets } from "@/lib/photoIntake";

const refs = (n: number) => Array.from({ length: n }, (_, index) => `dwlocal:ref-${index}`);

test("an undeclared ceiling is the server's default, not the absence of one", () => {
  expect(DW_DEFAULT_MAX_ITEMS).toBe(200);
  expect(effectiveMaxItems(undefined)).toBe(DW_DEFAULT_MAX_ITEMS);
  expect(effectiveMaxItems(0)).toBe(DW_DEFAULT_MAX_ITEMS);
  expect(effectiveMaxItems(-3)).toBe(DW_DEFAULT_MAX_ITEMS);
  expect(effectiveMaxItems(20)).toBe(20);
});

test("a declared ceiling stops the file after it, and says so by refusing to grow", () => {
  const full = refs(20);
  expect(mediaRefRoom(full, true, 20)).toBe(0);
  expect(appendMediaRef(full, "dwlocal:one-more", true, 20)).toEqual(full);

  const nearly = refs(19);
  expect(mediaRefRoom(nearly, true, 20)).toBe(1);
  expect(appendMediaRef(nearly, "dwlocal:one-more", true, 20)).toEqual([...nearly, "dwlocal:one-more"]);
});

const REGISTRY: DwRegistry = {
  version: "test",
  stages: [
    {
      key: "DESIGN_BRIEF",
      number: 2,
      title: "Design brief",
      entities: [
        {
          key: "brief",
          title: "Brief",
          cardinality: "SINGLETON",
          fields: [
            { key: "notes", label: "Notes", type: "TEXT", tier: "BASIC", required: false },
            {
              key: "motifPhotos",
              label: "Motif photographs",
              type: "IMAGE_LIST",
              tier: "BASIC",
              required: false,
              maxItems: 20
            },
            { key: "logPhotos", label: "Photographs", type: "IMAGE_LIST", tier: "BASIC", required: false },
            { key: "coverPhoto", label: "Cover photograph", type: "IMAGE", tier: "STANDARD", required: false }
          ]
        }
      ]
    }
  ]
} as unknown as DwRegistry;

test("a target carries the ceiling its field declared, and the silence where it declared none", () => {
  const targets = photoTargets(REGISTRY, "DESIGN_BRIEF", "brief");
  expect(targets.map((target) => target.fieldKey)).toEqual(["motifPhotos", "logPhotos", "coverPhoto"]);
  expect(targets[0].maxItems).toBe(20);
  expect(targets[1].maxItems).toBeUndefined();
  expect(targets[2].maxItems).toBeUndefined();
  expect(mediaRefRoom(refs(200), targets[1].multiple, targets[1].maxItems)).toBe(0);
});
