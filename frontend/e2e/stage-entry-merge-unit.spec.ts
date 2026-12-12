import { expect, test } from "@playwright/test";

import { buildStageEntries, emptyStage, type DwDraftStage } from "@/lib/designWorkshopStore";
import type { DwEntryData, DwStage } from "@/lib/designWorkshops";

const STAGE: DwStage = {
  number: 4,
  key: "CLUSTER_CRAFT_BACKGROUND",
  title: "Cluster and craft background",
  purpose: "",
  notes: "",
  optionalStage: false,
  entities: [
    {
      key: "clusterBackground",
      name: "DwClusterBackground",
      cardinality: "SINGLETON",
      title: "Cluster background",
      description: "",
      parent: "",
      labelField: "",
      fields: [
        { key: "artisanHouseholds", label: "Artisan households", type: "INT", tier: "BASIC", required: false },
        { key: "clusterHistory", label: "Cluster history", type: "LONG_TEXT", tier: "BASIC", required: false }
      ]
    },
    {
      key: "tool",
      name: "DwTool",
      cardinality: "COLLECTION",
      title: "Tools",
      description: "",
      parent: "",
      labelField: "name",
      fields: [{ key: "name", label: "Tool name", type: "TEXT", tier: "BASIC", required: false }]
    }
  ]
};

function neverRead(overrides: Partial<DwDraftStage> = {}): DwDraftStage {
  return { ...emptyStage(STAGE.key), ...overrides };
}

function alreadyRead(overrides: Partial<DwDraftStage> = {}): DwDraftStage {
  return { ...emptyStage(STAGE.key), serverLoadedAt: 1_700_000_000_000, ...overrides };
}

const singleton = (values: DwEntryData): Partial<DwDraftStage> => ({
  singletons: { clusterBackground: values }
});

test("a stage this browser never read sends what it has as a MERGE", () => {
  const { entries, rowKeys } = buildStageEntries(STAGE, neverRead(singleton({ artisanHouseholds: 412 })));

  expect(entries).toEqual([{ entityKey: "clusterBackground", data: { artisanHouseholds: 412 }, merge: true }]);
  expect(rowKeys).toEqual([null]);
});

test("a blank string is not an answer, so it does not unlock the send either", () => {
  expect(buildStageEntries(STAGE, neverRead(singleton({ clusterHistory: "" }))).entries).toEqual([]);
  expect(buildStageEntries(STAGE, neverRead(singleton({ clusterHistory: "   " }))).entries).toEqual([]);
  expect(buildStageEntries(STAGE, neverRead(singleton({ artisanHouseholds: null }))).entries).toEqual([]);

  expect(buildStageEntries(STAGE, neverRead(singleton({ artisanHouseholds: 0 }))).entries).toEqual([
    { entityKey: "clusterBackground", data: { artisanHouseholds: 0 }, merge: true }
  ]);
});

test("a stage this browser has read never carries the flag, even when it is empty", () => {
  expect(buildStageEntries(STAGE, alreadyRead(singleton({ artisanHouseholds: 412 }))).entries).toEqual([
    { entityKey: "clusterBackground", data: { artisanHouseholds: 412 } }
  ]);
  expect(buildStageEntries(STAGE, alreadyRead(singleton({}))).entries).toEqual([
    { entityKey: "clusterBackground", data: {} }
  ]);
  expect(buildStageEntries(STAGE, alreadyRead()).entries).toEqual([
    { entityKey: "clusterBackground", data: {} }
  ]);
});

const ROW = { name: "Pit loom", _entryId: "cm3k", _ordinal: 4, _clientKey: "k1" };

const SENT_ROW = {
  entityKey: "tool",
  entryId: "cm3k",
  ordinal: 0,
  data: { name: "Pit loom", _clientKey: "k1" }
};

test("a collection row on a stage this browser never read is sent as a MERGE", () => {
  const { entries, rowKeys } = buildStageEntries(STAGE, neverRead({ collections: { tool: [ROW] } }));
  const tools = entries.filter((entry) => entry.entityKey === "tool");

  expect(tools).toEqual([{ ...SENT_ROW, merge: true }]);
  expect(rowKeys[entries.indexOf(tools[0])]).toEqual({ entityKey: "tool", rowIndex: 0 });
});
