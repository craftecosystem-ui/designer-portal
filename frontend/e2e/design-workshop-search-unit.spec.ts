import { expect, test } from "@playwright/test";

import type { DwDraft } from "@/lib/designWorkshopStore";
import type { DwRegistry } from "@/lib/designWorkshops";
import {
  buildWorkshopSearchIndex,
  readStageFocus,
  searchWorkshop,
  workshopHitHref,
  type WorkshopSearchHit
} from "@/lib/workshopSearch";

const REGISTRY: DwRegistry = {
  version: "spec",
  enums: {
    fabricFamily: [
      { value: "COTTON", label: "Cotton" },
      { value: "MUGA_TUSSAR", label: "Wild silk" }
    ]
  },
  stages: [
    {
      number: 1,
      key: "SETUP",
      title: "Workshop setup",
      purpose: "",
      notes: "",
      optionalStage: false,
      entities: [
        {
          key: "workshopSetup",
          name: "DwWorkshopSetup",
          cardinality: "SINGLETON",
          title: "Workshop setup",
          description: "",
          parent: "",
          labelField: "",
          fields: [
            { key: "craftName", label: "Craft name", type: "TEXT", tier: "BASIC", required: false },
            { key: "craftRef", label: "Craft", type: "REF", tier: "BASIC", required: false, refModel: "Craft" },
            {
              key: "fabricFamily",
              label: "Fabric family",
              type: "ENUM",
              tier: "STANDARD",
              required: false,
              enum: "fabricFamily"
            },
            { key: "background", label: "Background", type: "RICH_TEXT", tier: "BASIC", required: false },
            { key: "retiredNote", label: "Retired note", type: "TEXT", tier: "BASIC", required: false, deprecated: true }
          ]
        }
      ]
    },
    {
      number: 5,
      key: "PROCESS",
      title: "Traditional process",
      purpose: "",
      notes: "",
      optionalStage: false,
      entities: [
        {
          key: "tool",
          name: "DwTool",
          cardinality: "COLLECTION",
          title: "Tools",
          description: "",
          parent: "",
          labelField: "name",
          fields: [
            { key: "name", label: "Tool name", type: "TEXT", tier: "BASIC", required: false },
            { key: "localName", label: "Local name", type: "TEXT", tier: "BASIC", required: false },
            { key: "tags", label: "Tags", type: "TAGS", tier: "STANDARD", required: false },
            { key: "photo", label: "Photograph", type: "IMAGE", tier: "STANDARD", required: false },
            {
              key: "photoCaption",
              label: "Photograph caption",
              type: "TEXT",
              tier: "STANDARD",
              required: false,
              captionFor: "photo"
            }
          ]
        }
      ]
    },
    {
      number: 13,
      key: "PROTOTYPE",
      title: "Prototype development",
      purpose: "",
      notes: "",
      optionalStage: false,
      entities: [
        {
          key: "prototype",
          name: "DwPrototype",
          cardinality: "COLLECTION",
          title: "Prototypes",
          description: "",
          parent: "",
          labelField: "name",
          fields: [{ key: "name", label: "Prototype name", type: "TEXT", tier: "BASIC", required: false }]
        },
        {
          key: "prototypeStageLog",
          name: "DwPrototypeStageLog",
          cardinality: "COLLECTION",
          title: "Stage log",
          description: "",
          parent: "prototype",
          labelField: "stageName",
          fields: [
            { key: "stageName", label: "Stage", type: "TEXT", tier: "BASIC", required: false },
            {
              key: "prototypeRef",
              label: "Prototype",
              type: "REF",
              tier: "BASIC",
              required: false,
              refModel: "DwPrototype"
            }
          ]
        }
      ]
    }
  ]
};

function stage(
  stageKey: string,
  singletons: Record<string, Record<string, unknown>>,
  collections: Record<string, Record<string, unknown>[]>
) {
  return {
    stageKey,
    singletons,
    collections,
    removedFrom: [],
    updatedAt: 0,
    dirtyAt: null,
    lastPushedAt: null,
    serverLoadedAt: 0,
    completeness: null,
    failure: null
  };
}

function draftWith(stages: Record<string, ReturnType<typeof stage>>): DwDraft {
  return {
    schemaVersion: 2,
    localId: "dwlocal-spec",
    remoteId: null,
    header: {
      title: "Spec workshop",
      templateId: "DCH_STANDARD",
      status: "DRAFT",
      craftName: null,
      clusterName: null,
      state: null,
      district: null,
      startDate: null,
      endDate: null,
      workshopId: null,
      notes: null,
      workshopCode: null,
      venue: null,
      designerName: null
    },
    headerDirtyAt: null,
    stages,
    createdAt: 0,
    updatedAt: 0,
    registryVersion: "spec",
    ownerUserId: null,
    lastSyncedAt: null,
    failure: null
  } as unknown as DwDraft;
}

const DRAFT = draftWith({
  SETUP: stage(
    "SETUP",
    {
      workshopSetup: {
        craftName: "Sāmbalpurī bandha",
        craftRef: "cmcraft000000000000000001",
        fabricFamily: "MUGA_TUSSAR",
        background: {
          blocks: [
            { kind: "PARAGRAPH", spans: [{ text: "The ground was left undyed rather than the usual indigo." }] },
            { kind: "BULLET_ITEM", spans: [{ text: "Vat dyeing is done in the shared dye house." }] }
          ]
        },
        retiredNote: "This field is deprecated and no form draws it."
      }
    },
    {}
  ),
  PROCESS: stage("PROCESS", {}, {
    tool: [
      {
        _clientKey: "tool-1",
        name: "Four-treadle pit loom",
        localName: "Gada tanta (ଗାଡ଼ ତନ୍ତ)",
        tags: ["Loom", "Pit"],
        photo: "cmmedia00000000000000001",
        photoCaption: "Pit loom in the weaving room at Barpali."
      }
    ]
  }),
  PROTOTYPE: stage("PROTOTYPE", {}, {
    prototype: [{ _entryId: "cmproto00000000000000001", _clientKey: "proto-1", name: "Phoda kumbha table runner" }],
    prototypeStageLog: [
      { _clientKey: "log-1", stageName: "Warping and beam dressing", prototypeRef: "cmproto00000000000000001" }
    ]
  })
});

const INDEX = buildWorkshopSearchIndex(REGISTRY, DRAFT);

function hitsFor(query: string): WorkshopSearchHit[] {
  return searchWorkshop(INDEX, query).hits;
}

function only(query: string): WorkshopSearchHit {
  const hits = hitsFor(query);
  expect(hits, `"${query}" matched exactly one field`).toHaveLength(1);
  return hits[0];
}

function marked(hit: WorkshopSearchHit): string {
  return hit.snippet.segments.map((segment) => (segment.match ? `[${segment.text}]` : segment.text)).join("");
}

test("an Odia query finds an Odia value, and says which field it is in", () => {
  const hit = only("ତନ୍ତ");
  expect(hit.stageNumber).toBe(5);
  expect(hit.stageTitle).toBe("Traditional process");
  expect(hit.entityTitle).toBe("Tools");
  expect(hit.recordTitle).toBe("Four-treadle pit loom");
  expect(hit.fieldLabel).toBe("Local name");
  expect(marked(hit)).toContain("[ତନ୍ତ]");
});

test("an empty query shows nothing, not everything", () => {
  const result = searchWorkshop(INDEX, "");
  expect(result.hits).toHaveLength(0);
  expect(result.total).toBe(0);
  expect(result.status).toBe("IDLE");
  expect(INDEX.fieldCount).toBeGreaterThan(5);
  expect(INDEX.stageCount).toBe(3);
});

test("a hit's link carries the stage, the field and the row, and reads back identically", () => {
  const hit = only("ତନ୍ତ");
  const href = workshopHitHref("cmsik2jg8000eh8xc1lcy661a", hit);
  expect(href.startsWith("/design-workshops/cmsik2jg8000eh8xc1lcy661a/stages/PROCESS?")).toBe(true);

  const focus = readStageFocus(new URL(href, "http://localhost").searchParams);
  expect(focus).toEqual({ entityKey: "tool", fieldKey: "localName", rowKey: "tool-1" });
});
