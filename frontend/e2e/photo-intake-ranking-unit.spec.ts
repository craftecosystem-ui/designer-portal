import { test, expect } from "@playwright/test";

import {
  buildAnchors,
  intakePhotos,
  intakeSummary,
  type WorkshopAnchor
} from "@/lib/photoIntake";
import type { DwRegistry, DwStageData } from "@/lib/designWorkshops";

function anchor(over: Partial<WorkshopAnchor> & Pick<WorkshopAnchor, "start" | "end">): WorkshopAnchor {
  return {
    stageKey: "STAGE",
    stageNumber: 1,
    stageTitle: "Stage",
    entityKey: "entity",
    entityTitle: "Entity",
    rowKey: null,
    rowLabel: null,
    fieldLabel: "Date",
    kind: over.start === over.end ? "DAY" : "SPAN",
    ...over
  };
}

const WORKSHOP_WINDOW = anchor({
  stageKey: "WORKSHOP_IDENTIFICATION",
  stageNumber: 1,
  stageTitle: "Workshop Identification",
  entityKey: "workshop",
  entityTitle: "Workshop",
  fieldLabel: "Start date – End date",
  kind: "SPAN",
  start: "2026-02-12",
  end: "2026-02-26"
});

const LOG_14 = anchor({
  stageKey: "PROTOTYPE_DEVELOPMENT",
  stageNumber: 13,
  stageTitle: "Prototype Development",
  entityKey: "prototypeStageLog",
  entityTitle: "Stage logs",
  rowKey: "row-14",
  rowLabel: "Warping the loom",
  fieldLabel: "Date",
  start: "2026-02-14",
  end: "2026-02-14"
});

const LOG_18 = anchor({
  stageKey: "PROTOTYPE_DEVELOPMENT",
  stageNumber: 13,
  stageTitle: "Prototype Development",
  entityKey: "prototypeStageLog",
  entityTitle: "Stage logs",
  rowKey: "row-18",
  rowLabel: "Dyeing the weft",
  fieldLabel: "Date",
  start: "2026-02-18",
  end: "2026-02-18"
});

const CLOSING = anchor({
  stageKey: "INSPECTION_CLOSING",
  stageNumber: 19,
  stageTitle: "Inspection & Closing",
  entityKey: "closing",
  entityTitle: "Closing",
  fieldLabel: "Closing date",
  start: "2026-02-26",
  end: "2026-02-26"
});

const ANCHORS = [WORKSHOP_WINDOW, LOG_14, LOG_18, CLOSING];

const photo = (fileName: string, takenAt: string | null, takenAtOffset?: string | null) => ({
  fileName,
  takenAt,
  takenAtOffset
});

test("nothing is dropped: every file picked comes back as a row, in the order picked", () => {
  const rows = intakePhotos(
    [
      photo("c.jpg", "2026:02:18 08:00:00"),
      photo("a.png", null),
      photo("b.jpg", "2026:01:01 12:00:00"),
      photo("d.jpg", "2026:02:14 10:00:00")
    ],
    ANCHORS
  );

  expect(rows.map((row) => row.fileName)).toEqual(["c.jpg", "a.png", "b.jpg", "d.jpg"]);
  expect(intakeSummary(rows)).toEqual({ total: 4, proposed: 2, manual: 2 });
});

const REGISTRY: DwRegistry = {
  version: "test",
  enums: {},
  stages: [
    {
      number: 1,
      key: "WORKSHOP_IDENTIFICATION",
      title: "Workshop Identification",
      purpose: "",
      notes: "",
      optionalStage: false,
      entities: [
        {
          key: "workshop",
          name: "DwWorkshop",
          cardinality: "SINGLETON",
          title: "Workshop",
          description: "",
          parent: "",
          labelField: "",
          fields: [
            { key: "startDate", label: "Start date", type: "DATE", tier: "BASIC", required: true },
            { key: "endDate", label: "End date", type: "DATE", tier: "BASIC", required: true },
            { key: "coverPhoto", label: "Cover photograph", type: "IMAGE", tier: "STANDARD", required: false }
          ]
        }
      ]
    },
    {
      number: 13,
      key: "PROTOTYPE_DEVELOPMENT",
      title: "Prototype Development",
      purpose: "",
      notes: "",
      optionalStage: false,
      entities: [
        {
          key: "prototypeStageLog",
          name: "DwPrototypeStageLog",
          cardinality: "COLLECTION",
          title: "Stage logs",
          description: "",
          parent: "",
          labelField: "activity",
          fields: [
            { key: "logDate", label: "Date", type: "DATE", tier: "BASIC", required: true },
            { key: "activity", label: "Activity", type: "TEXT", tier: "BASIC", required: true },
            { key: "logPhotos", label: "Photographs", type: "IMAGE_LIST", tier: "BASIC", required: false }
          ]
        }
      ]
    }
  ]
};

const STAGE_DATA: Record<string, DwStageData> = {
  WORKSHOP_IDENTIFICATION: {
    singleton: { startDate: "2026-02-12", endDate: "2026-02-26" },
    collections: {}
  },
  PROTOTYPE_DEVELOPMENT: {
    singleton: {},
    collections: {
      prototypeStageLog: [
        { _clientKey: "row-a", _entryId: "server-a", logDate: "2026-02-14", activity: "Warping the loom" },
        { _entryId: "row-b", logDate: "2026-02-18", activity: "Dyeing the weft" },
        { _clientKey: "row-c", logDate: "", activity: "Undated note" }
      ]
    }
  }
};

test("the end-to-end path from registry to proposal picks the log row over the window", () => {
  const built = buildAnchors(REGISTRY, STAGE_DATA);
  const [row] = intakePhotos([photo("DSC_0041.JPG", "2026:02:14 10:22:33")], built);

  expect(row.proposals[0].anchor.stageKey).toBe("PROTOTYPE_DEVELOPMENT");
  expect(row.proposals[0].anchor.entityKey).toBe("prototypeStageLog");
  expect(row.proposals[0].anchor.rowKey).toBe("row-a");
});
