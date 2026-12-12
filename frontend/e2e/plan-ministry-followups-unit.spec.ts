import { expect, test } from "@playwright/test";

import { DW_COPIED_SOURCE, countedSingleton, pendingCopyKeys, splitKeptCopies } from "@/lib/designWorkshops";
import { copiesAfterPush, copyMarksBody, emptyStage, type DwDraftStage } from "@/lib/designWorkshopStore";

function stageWith(copiedFrom: Record<string, string>): DwDraftStage {
  return { ...emptyStage("CLUSTER_CRAFT_BACKGROUND"), copiedFrom };
}

test.describe("C9 copy marks", () => {
  test("copyMarksBody sends only a non-empty map", () => {
    expect(copyMarksBody(undefined)).toEqual({});
    expect(copyMarksBody(stageWith({}))).toEqual({});
    expect(copyMarksBody(stageWith({ history: "w0" }))).toEqual({ copiedFrom: { history: "w0" } });
  });

  test("an accepted push moves the marks into a copied stamp", () => {
    const stage = stageWith({ history: "w0", craftIntroduction: "w1" });
    const settled = copiesAfterPush(stage, { history: "w0", craftIntroduction: "w1" });
    expect(settled.copiedFrom).toEqual({});
    expect(settled.provenance?.singleton?.history?.source).toBe(DW_COPIED_SOURCE);
    expect(settled.provenance?.singleton?.history?.copiedFrom?.workshopId).toBe("w0");
    expect(copyMarksBody({ ...stage, ...settled })).toEqual({});
  });

  test("a box re-copied from another workshop during the round trip keeps its newer mark", () => {
    const settled = copiesAfterPush(stageWith({ history: "w9" }), { history: "w0" });
    expect(settled).toEqual({});
  });

  test("copy, sync, then one press of Keep as is confirms on the server and the box counts", () => {
    let stage = stageWith({ history: "w0" });
    const singleton = { history: "Our history", craftIntroduction: "Typed" };
    expect([...pendingCopyKeys(stage.copiedFrom!, stage.provenance?.singleton, new Set())]).toEqual(["history"]);
    stage = { ...stage, ...copiesAfterPush(stage, copyMarksBody(stage).copiedFrom) };
    const hidden = pendingCopyKeys(stage.copiedFrom ?? {}, stage.provenance?.singleton, new Set());
    expect([...hidden]).toEqual(["history"]);
    expect(countedSingleton(singleton, hidden)).toEqual({ craftIntroduction: "Typed" });
    expect(splitKeptCopies(["history"], stage.copiedFrom ?? {})).toEqual({ local: [], remote: ["history"] });
    const confirmed = { history: { source: "designer" } };
    const after = pendingCopyKeys(stage.copiedFrom ?? {}, confirmed, new Set());
    expect(after.size).toBe(0);
    expect(countedSingleton(singleton, after)).toEqual(singleton);
  });
});
