import { expect, test } from "@playwright/test";

import { draftReportInput, type DraftLike } from "@/lib/offlineReport/generate";
import { sourcesAreUsable } from "@/lib/offlineReport/reportCache";
import { allReportAssetUrls } from "@/lib/offlineReport/offlineAssets";
const DAY = 24 * 60 * 60 * 1000;

test.describe("a kept copy is served to the account that fetched it and to no other", () => {
  const record = { workshopId: "w", ownerUserId: "u1", storedAt: 1000, sources: {} as never };
  test("another account on the same browser", () => {
    expect(sourcesAreUsable(record, "u2", 1000 + DAY)).toBe(false);
  });
  test("nobody signed in", () => {
    expect(sourcesAreUsable(record, null, 1000 + DAY)).toBe(false);
  });
});

test.describe("the draft is read the way the server reads a workshop", () => {
  const draft: DraftLike = {
    localId: "dwlocal-1",
    remoteId: null,
    header: {
      title: "Offline workshop",
      templateId: "DCH_STANDARD",
      workshopCode: null,
      craftName: null,
      clusterName: "Barpali",
      state: "Odisha",
      designerName: null
    },
    stages: {
      WORKSHOP_SETUP: {
        singletons: { workshopSetup: { craftName: "Ikat", implementingAgency: "Cooperative" } },
        collections: {}
      },
      WORKSHOP_PLAN_PARTICIPANTS_OPENING: {
        singletons: {},
        collections: { participant: [{ _clientKey: "k1", name: "Kamla Devi" }] },
        custom: { q1: "yes" }
      }
    }
  };

  test("a header left blank on this device is filled from stage 1, as the server's columns are", () => {
    const input = draftReportInput(draft, null);
    expect(input.workshop.craftName).toBe("Ikat");
    expect(input.workshop.implementingAgency).toBe("Cooperative");
    expect(input.workshop.clusterName).toBe("Barpali");
  });

  test("rows and the designer's own answers travel; an empty singleton is not invented", () => {
    const input = draftReportInput(draft, null);
    expect(input.stages.WORKSHOP_PLAN_PARTICIPANTS_OPENING.collections.participant).toHaveLength(1);
    expect(input.stages.WORKSHOP_PLAN_PARTICIPANTS_OPENING.custom).toEqual({ q1: "yes" });
    expect(input.stages.WORKSHOP_PLAN_PARTICIPANTS_OPENING.singleton).toEqual({});
  });
});

test.describe("the service worker caches the application and never the data", () => {
  test("every asset a file written offline needs is under a path the worker keeps", () => {
    for (const url of allReportAssetUrls()) expect(url).toMatch(/^\/(report-fonts|boundaries)\//);
  });
});
