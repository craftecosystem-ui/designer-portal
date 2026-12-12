import { expect, test } from "@playwright/test";

import {
  artisanSetKey,
  interviewScopeIsNarrowed,
  interviewScopeKey,
  workshopArtisanParams
} from "@/components/questionnaires/interviewArtisans";

test("a named ordinary workshop is sent as the PLURAL workshopIds and nothing else", () => {
  const params = workshopArtisanParams({ workshopId: "w1", designWorkshopId: "" }, 1);

  expect(params.workshopIds, "the scope must reach the server").toBe("w1");
  expect(params.workshopId, "the singular must never go with the plural").toBeUndefined();
});

test("no workshop at all sends no scope — absent means every artisan, everywhere in this stack", () => {
  const params = workshopArtisanParams({ workshopId: "", designWorkshopId: "" }, 1);

  expect(params.workshopIds).toBeUndefined();
  expect(params.designWorkshopId).toBeUndefined();
  expect(interviewScopeIsNarrowed({ workshopId: "", designWorkshopId: "" })).toBe(false);
});

const UNFILED = { workshopId: "", designWorkshopId: "" };

test("the WORKSHOP is part of the key, so two workshops are two sittings", () => {
  const ids = ["a2", "a1"];
  const atW1 = artisanSetKey(ids, { workshopId: "w1", designWorkshopId: "" });
  const atW2 = artisanSetKey(ids, { workshopId: "w2", designWorkshopId: "" });
  expect(atW1).toBe("w1||a1,a2");
  expect(atW2).toBe("w2||a1,a2");
  expect(atW1, "the same people at two workshops are two different keys").not.toBe(atW2);

  expect(artisanSetKey(ids, { workshopId: "", designWorkshopId: "w1" })).toBe("|w1|a1,a2");
  expect(artisanSetKey(ids, { workshopId: "", designWorkshopId: "w1" })).not.toBe(atW1);

  expect(artisanSetKey(ids, UNFILED)).toBe("||a1,a2");
  expect(artisanSetKey(ids, UNFILED)).toBe(artisanSetKey(["a1", "a2"], UNFILED));

  expect(atW1.startsWith(`${interviewScopeKey({ workshopId: "w1", designWorkshopId: "" })}|`)).toBe(
    true
  );
});
