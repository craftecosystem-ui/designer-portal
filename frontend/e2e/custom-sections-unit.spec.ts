import { expect, test } from "@playwright/test";

import {
  CUSTOM_ENTITY_KEY,
  customFieldsForStage,
  customSectionEntity,
  definitionBody,
  editableSections,
  retiredFields,
  sectionsForStage,
  type DwCustomDefinition,
  type DwCustomField,
  type DwCustomSection
} from "@/lib/customSections";
import { buildStageEntries, emptyStage, type DwDraftStage } from "@/lib/designWorkshopStore";
import type { DwStage } from "@/lib/designWorkshops";

const SERVER_FIELD: DwCustomField = JSON.parse(`
{
  "id": "cmfield00000000000000001",
  "key": "loomCount",
  "label": "How many looms?",
  "type": "INT",
  "tier": "BASIC",
  "required": true,
  "help": "Count the working ones only.",
  "unit": "looms",
  "options": [],
  "maxLength": 0,
  "minValue": 0,
  "maxValue": 400,
  "sortOrder": 0,
  "retired": false,
  "supersededById": null
}
`);

const SERVER_SECTION: DwCustomSection = JSON.parse(`
{
  "id": "cmsection000000000000001",
  "key": "loomShed",
  "stageKey": "CLUSTER_CRAFT_BACKGROUND",
  "title": "Loom shed",
  "description": "The shed behind the co-operative office.",
  "sortOrder": 0,
  "revision": 1,
  "retired": false,
  "fields": []
}
`);

function field(overrides: Partial<DwCustomField>): DwCustomField {
  return { ...SERVER_FIELD, ...overrides };
}

function section(overrides: Partial<DwCustomSection>): DwCustomSection {
  return { ...SERVER_SECTION, ...overrides };
}

function definition(sections: DwCustomSection[], version = "d1"): DwCustomDefinition {
  return { customSchemaVersion: version, sections, fetchedAt: "2026-08-12T09:00:00+00:00" };
}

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
      fields: [{ key: "artisanHouseholds", label: "Artisan households", type: "INT", tier: "BASIC", required: true }]
    },
    {
      key: "tool",
      name: "DwTool",
      cardinality: "COLLECTION",
      title: "Tools",
      description: "",
      parent: "",
      labelField: "name",
      fields: [{ key: "name", label: "Tool name", type: "TEXT", tier: "BASIC", required: true }]
    }
  ]
};

function neverRead(overrides: Partial<DwDraftStage> = {}): DwDraftStage {
  return { ...emptyStage(STAGE.key), ...overrides };
}

function alreadyRead(overrides: Partial<DwDraftStage> = {}): DwDraftStage {
  return { ...emptyStage(STAGE.key), serverLoadedAt: 1_700_000_000_000, ...overrides };
}

test("what comes back is not what may be sent: id, retired and supersededById never enter a PUT body", () => {
  const body = definitionBody([section({ fields: [field({})] })]);
  const sent = body.sections[0].fields[0] as Record<string, unknown>;
  expect(Object.keys(sent).sort()).toEqual(
    ["help", "key", "label", "maxLength", "maxValue", "minValue", "options", "required", "sortOrder", "tier", "type", "unit"]
  );
  expect(Object.keys(body.sections[0]).sort()).toEqual(
    ["description", "fields", "key", "sortOrder", "stageKey", "title"]
  );
  const two = definitionBody([section({ key: "b", sortOrder: 9 }), section({ key: "a", sortOrder: 9 })]);
  expect(two.sections.map((entry) => [entry.key, entry.sortOrder])).toEqual([["b", 0], ["a", 1]]);
});

test("a retired field is never dropped from a read, and a retired SECTION retires its fields", () => {
  const live = field({ key: "a", retired: false });
  const gone = field({ key: "b", retired: true, sortOrder: 1 });
  const held = definition([section({ retired: true, fields: [live, gone] })]);

  const fields = customFieldsForStage(held, STAGE.key);
  expect(fields.map((entry) => entry.key)).toEqual(["a", "b"]);
  expect(fields.every((entry) => entry.retired)).toBe(true);
});

test("a RETIRED SECTION is never named in a PUT body, because naming one un-retires it", () => {
  const body = definitionBody([
    section({ key: "gone", retired: true, fields: [field({ key: "a", retired: true })] }),
    section({ key: "live", fields: [field({ key: "b" })] })
  ]);
  expect(body.sections.map((entry) => entry.key)).toEqual(["live"]);
  expect(body.sections[0].sortOrder).toBe(0);
});

test("the field order in a body is the ARRAY's position, not the stored sortOrder", () => {
  const moved = definitionBody([
    section({
      fields: [
        field({ key: "second", label: "Second", sortOrder: 1 }),
        field({ key: "first", label: "First", sortOrder: 0 })
      ]
    })
  ]);
  expect(moved.sections[0].fields.map((entry) => [entry.key, entry.sortOrder])).toEqual([
    ["second", 0],
    ["first", 1]
  ]);
});

test("the editable projection drops what may not be typed into, and keeps everything else", () => {
  const held = [
    section({ key: "gone", retired: true, fields: [field({ key: "a", retired: true })] }),
    section({
      key: "live",
      fields: [field({ key: "b" }), field({ key: "c", retired: true, sortOrder: 1 })]
    })
  ];
  const editable = editableSections(held);
  expect(editable.map((entry) => entry.key)).toEqual(["live"]);
  expect(editable[0].fields.map((entry) => entry.key)).toEqual(["b"]);
  expect(held[1].fields).toHaveLength(2);
});

test("a retired SECTION's fields read as retired to every reader, so no form can draw one as live", () => {
  const held = definition([section({ retired: true, fields: [field({ key: "a", retired: false })] })]);
  const [only] = sectionsForStage(held, STAGE.key);
  expect(only.fields.every((entry) => entry.retired)).toBe(true);
  expect(customSectionEntity(only).fields).toEqual([]);
  expect(retiredFields(only, { a: 12 }).map((entry) => entry.key)).toEqual(["a"]);
});

test("a browser holding no custom answers sends NO _custom entry at all", () => {
  for (const stage of [neverRead(), alreadyRead(), neverRead({ custom: {} }), alreadyRead({ custom: {} })]) {
    expect(buildStageEntries(STAGE, stage).entries.filter((entry) => entry.entityKey === CUSTOM_ENTITY_KEY)).toEqual([]);
  }
});

test("a never-read stage with one custom answer sends it as a MERGE", () => {
  const { entries, rowKeys } = buildStageEntries(STAGE, neverRead({ custom: { loomCount: 12 } }));
  const custom = entries.filter((entry) => entry.entityKey === CUSTOM_ENTITY_KEY);
  expect(custom).toEqual([{ entityKey: CUSTOM_ENTITY_KEY, data: { loomCount: 12 }, merge: true }]);
  expect(rowKeys).toHaveLength(entries.length);
  expect(rowKeys[entries.indexOf(custom[0])]).toBeNull();
});

test("a stage this browser HAS read sends an empty container, because that is a designer clearing it", () => {
  expect(
    buildStageEntries(STAGE, alreadyRead({ custom: { loomCount: null } })).entries.filter(
      (entry) => entry.entityKey === CUSTOM_ENTITY_KEY
    )
  ).toEqual([{ entityKey: CUSTOM_ENTITY_KEY, data: { loomCount: null } }]);
});

test("no _custom entry ever carries merge:false", () => {
  const shapes: DwDraftStage[] = [
    neverRead({ custom: { loomCount: 1 } }),
    alreadyRead({ custom: { loomCount: 1 } }),
    alreadyRead({ custom: { loomCount: null }, collections: { tool: [{ name: "Pit loom" }] } })
  ];
  for (const stage of shapes) {
    for (const entry of buildStageEntries(STAGE, stage).entries) {
      expect(entry.merge === undefined || entry.merge === true).toBe(true);
    }
  }
});

test("a blank custom answer does not unlock the send on a never-read stage, and a zero does", () => {
  for (const value of ["", "   ", null]) {
    expect(
      buildStageEntries(STAGE, neverRead({ custom: { loomCount: value as never } })).entries.filter(
        (entry) => entry.entityKey === CUSTOM_ENTITY_KEY
      )
    ).toEqual([]);
  }
  expect(
    buildStageEntries(STAGE, neverRead({ custom: { loomCount: 0 } })).entries.filter(
      (entry) => entry.entityKey === CUSTOM_ENTITY_KEY
    )
  ).toEqual([{ entityKey: CUSTOM_ENTITY_KEY, data: { loomCount: 0 }, merge: true }]);
});
