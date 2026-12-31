import { expect, test } from "@playwright/test";

import { craftChangeClearsArtisan, craftsChangeClearsArtisans } from "@/components/forms/recordPickers";
import type { Artisan } from "@/lib/types";

const artisan = (id: string, craftId: string | null): Artisan =>
  ({ id, name: `Artisan ${id}`, place: "Bagru", craftId }) as unknown as Artisan;

test("an artisan merely absent from the loaded page does not count as the wrong craft", () => {
  expect(
    craftChangeClearsArtisan({ nextCraftId: "c2", artisanId: "off-page", artisans: [artisan("a", "c1")] })
  ).toBe(false);

  expect(
    craftChangeClearsArtisan({ nextCraftId: "c2", artisanId: "a", artisans: [artisan("a", "c1")] })
  ).toBe(true);

  expect(
    craftChangeClearsArtisan({ nextCraftId: "c1", artisanId: "a", artisans: [artisan("a", "c1")] })
  ).toBe(false);

  expect(
    craftChangeClearsArtisan({ nextCraftId: "c2", artisanId: "a", artisans: [artisan("a", null)] })
  ).toBe(false);

  expect(craftChangeClearsArtisan({ nextCraftId: "c2", artisanId: "", artisans: [] })).toBe(false);
  expect(
    craftChangeClearsArtisan({ nextCraftId: "", artisanId: "a", artisans: [artisan("a", "c1")] })
  ).toBe(false);
});

test("a craft DESELECTION drops only the artisans it actually contradicts", () => {
  const artisans = [artisan("a1", "c1"), artisan("a2", "c2"), artisan("a3", null)];

  expect(
    craftsChangeClearsArtisans({
      nextCraftIds: ["c1"],
      removedCraftIds: ["c2"],
      artisanIds: ["a1", "a2"],
      artisans
    })
  ).toEqual(["a2"]);

  expect(
    craftsChangeClearsArtisans({
      nextCraftIds: ["c1", "c2"],
      removedCraftIds: [],
      artisanIds: ["a1", "a2"],
      artisans
    })
  ).toEqual([]);

  expect(
    craftsChangeClearsArtisans({
      nextCraftIds: ["c1"],
      removedCraftIds: ["c2"],
      artisanIds: ["off-page", "a3"],
      artisans
    })
  ).toEqual([]);

  expect(
    craftsChangeClearsArtisans({
      nextCraftIds: [],
      removedCraftIds: ["c1", "c2"],
      artisanIds: ["a1", "a2", "a3", "off-page"],
      artisans
    })
  ).toEqual(["a1", "a2"]);
});

test("ADDING a craft drops nobody, including artisans of crafts that were never ticked", () => {
  const artisans = [artisan("a-of-x", "x"), artisan("b-of-warli", "warli")];

  expect(
    craftsChangeClearsArtisans({
      nextCraftIds: ["x", "z"],
      removedCraftIds: [],
      artisanIds: ["a-of-x", "b-of-warli"],
      artisans
    })
  ).toEqual([]);

  expect(
    craftsChangeClearsArtisans({
      nextCraftIds: ["x"],
      removedCraftIds: ["z"],
      artisanIds: ["a-of-x", "b-of-warli"],
      artisans
    })
  ).toEqual([]);

  expect(
    craftsChangeClearsArtisans({
      nextCraftIds: ["x"],
      removedCraftIds: ["warli"],
      artisanIds: ["a-of-x", "b-of-warli"],
      artisans
    })
  ).toEqual(["b-of-warli"]);
});
