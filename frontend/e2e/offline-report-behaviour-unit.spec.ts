import { expect, test } from "@playwright/test";

import { draftReportInput, droppedWarnings, reportFileName, type DraftLike } from "@/lib/offlineReport/generate";
import { MAX_AGE_MS, MEDIA_BUDGET_BYTES, planEviction, sourcesAreUsable } from "@/lib/offlineReport/reportCache";
import { allReportAssetUrls } from "@/lib/offlineReport/offlineAssets";
const DAY = 24 * 60 * 60 * 1000;

test.describe("the photograph cache keeps to its limits", () => {
  test("nothing is evicted while the cache is inside its budget and nothing is stale", () => {
    const now = 100 * DAY;
    expect(planEviction([{ id: "a", sizeBytes: 10, usedAt: now - DAY }], now)).toEqual([]);
  });

  test("a photograph unused for longer than the age limit goes, whatever room is left", () => {
    const now = 100 * DAY;
    expect(planEviction([{ id: "old", sizeBytes: 1, usedAt: now - MAX_AGE_MS - 1 }], now)).toEqual(["old"]);
  });

  test("over budget, the least recently used go first and only until it fits", () => {
    const now = 100 * DAY;
    const big = MEDIA_BUDGET_BYTES / 2;
    const doomed = planEviction(
      [
        { id: "newest", sizeBytes: big, usedAt: now - 1 },
        { id: "oldest", sizeBytes: big, usedAt: now - 3 },
        { id: "middle", sizeBytes: big, usedAt: now - 2 }
      ],
      now
    );
    expect(doomed).toEqual(["oldest"]);
  });
});

test.describe("a kept copy is served to the account that fetched it and to no other", () => {
  const record = { workshopId: "w", ownerUserId: "u1", storedAt: 1000, sources: {} as never };
  test("the same account, within the age limit", () => {
    expect(sourcesAreUsable(record, "u1", 1000 + DAY)).toBe(true);
  });
  test("another account on the same browser", () => {
    expect(sourcesAreUsable(record, "u2", 1000 + DAY)).toBe(false);
  });
  test("nobody signed in", () => {
    expect(sourcesAreUsable(record, null, 1000 + DAY)).toBe(false);
  });
  test("stale", () => {
    expect(sourcesAreUsable(record, "u1", 1000 + MAX_AGE_MS + 1)).toBe(false);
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

  test("a workshop that was never uploaded is built under its local id", () => {
    const input = draftReportInput(draft, null, new Date("2026-10-10T09:30:00.123Z"));
    expect(input.workshop.id).toBe("dwlocal-1");
    expect(input.generatedAt).toBe("2026-10-10T09:30:00Z");
    expect(input.sources).toBeNull();
  });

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

test.describe("what a file written on the device says beside it", () => {
  test("the file is named as the server names it", () => {
    const at = new Date("2026-10-10T00:00:00Z");
    expect(reportFileName({ workshopCode: "DW-OD-2026-014", title: "x" }, "PDF", at)).toBe(
      "DesignWorkshop_Workshop_2026-10-10_DW-OD-2026-014_Report.pdf"
    );
    expect(
      reportFileName(
        { workshopCode: null, title: "Sambalpuri ikat / Barpali", clusterName: "Barpali", district: "Bargarh", craftName: "Ikat" },
        "DOCX",
        at
      )
    ).toBe("DesignWorkshop_Workshop_2026-10-10_Barpali-Bargarh_Ikat_Sambalpuri-Ikat-Barpali_Report.docx");
  });

  test("each kind of loss is named for what it is, and none of them mentions a server", () => {
    const said = droppedWarnings(["map:india", "chart:BAR", "cmgmedia1"]).join(" ");
    expect(said).toContain("locator map");
    expect(said).toContain("1 figure could not be drawn. Its numbers");
    expect(said).toContain("1 photograph is not on this device");
    expect(said).not.toMatch(/server|endpoint|API|HTTP/i);
  });
});

test.describe("the service worker caches the application and never the data", () => {
  test("every asset a file written offline needs is under a path the worker keeps", () => {
    for (const url of allReportAssetUrls()) expect(url).toMatch(/^\/(report-fonts|boundaries)\//);
  });
});
