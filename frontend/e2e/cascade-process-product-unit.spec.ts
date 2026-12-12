import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { referenceHydrationFor, type DwEntity, type DwField } from "@/lib/designWorkshops";

const ROOT = join(__dirname, "..");
const SCHEMA = join(ROOT, "..", "android", "app", "src", "main", "assets", "design-workshop-schema.json");

type SchemaDump = { stages: Array<{ key: string; entities: DwEntity[] }> };

const registry = JSON.parse(readFileSync(SCHEMA, "utf8")) as SchemaDump;
const entities = new Map(registry.stages.flatMap((stage) => stage.entities).map((entity) => [entity.key, entity]));

function entityOf(key: string): DwEntity {
  const entity = entities.get(key);
  if (!entity) throw new Error(`the bundled registry has no entity "${key}"`);
  return entity;
}

function fieldOf(entityKey: string, fieldKey: string): DwField {
  const found = entityOf(entityKey).fields.find((candidate) => candidate.key === fieldKey);
  if (!found) throw new Error(`the bundled registry has no ${entityKey}.${fieldKey}`);
  return found;
}

const PROCESS_ENTITIES = ["traditionalProcess", "processStep"] as const;

test("both process pickers reach the clients declaring the product as their parent", () => {
  for (const entityKey of PROCESS_ENTITIES) {
    const child = fieldOf(entityKey, "processRef");
    expect(child.refFilterBy, `${entityKey}.processRef`).toBe("productRef");
    expect(child.refModel).toBe("Process");

    const parent = fieldOf(entityKey, "productRef");
    expect(parent.type, `${entityKey}.productRef`).toBe("REF");
    expect(parent.refModel).toBe("ProductDocumentation");
    expect(parent.refScope).toBe("WORKSHOP");
    expect(child.refScope).toBe("WORKSHOP");
    expect(parent.tier).not.toBe("BASIC");
    expect(parent.reportRole).toBe("HIDDEN");
  }
});

test("the parent is declared before the picker it narrows, and the picker before the boxes it fills", () => {
  for (const entityKey of PROCESS_ENTITIES) {
    const keys = entityOf(entityKey).fields.map((field) => field.key);
    expect(keys.indexOf("productRef"), entityKey).toBeGreaterThan(-1);
    expect(keys.indexOf("productRef")).toBeLessThan(keys.indexOf("processRef"));
    expect(keys.indexOf("processRef")).toBeLessThan(keys.indexOf("documentedFor"));
  }
});

test("the cascade's parent is a REF and never the text box holding the product's name", () => {
  for (const entityKey of PROCESS_ENTITIES) {
    const entity = entityOf(entityKey);
    for (const field of entity.fields) {
      if (!field.refFilterBy) continue;
      const parent = entity.fields.find((candidate) => candidate.key === field.refFilterBy);
      expect(parent, `${entityKey}.${field.key} names a parent that is not a field of the entity`).toBeTruthy();
      expect(parent?.type, `${entityKey}.${field.key}'s parent must be a REF, not a name box`).toBe("REF");
    }
  }
});

test("documentedFor is answered by the product the designer picked, and by the process as a fallback", () => {
  for (const entityKey of PROCESS_ENTITIES) {
    const entity = entityOf(entityKey);
    const fromParent = referenceHydrationFor(entity, fieldOf(entityKey, "productRef"));
    expect(fromParent, `${entityKey}.productRef`).toEqual({ name: "documentedFor" });

    const fromChild = referenceHydrationFor(entity, fieldOf(entityKey, "processRef"));
    expect(fromChild.productName, `${entityKey}.processRef`).toBe("documentedFor");
  }
});

test("only a cascaded child can have its copied values popped, so an unlink keeps what it filled in", () => {
  const cascaded: string[] = [];
  for (const stage of registry.stages) {
    for (const entity of stage.entities) {
      for (const field of entity.fields) {
        if (!field.refFilterBy) continue;
        if (Object.keys(referenceHydrationFor(entity, field)).length === 0) continue;
        cascaded.push(`${entity.key}.${field.key}`);
      }
    }
  }
  expect(cascaded.sort()).toEqual([
    "existingProduct.productRef",
    "processStep.processRef",
    "prototype.productRef",
    "traditionalProcess.processRef",
  ]);
  expect(cascaded, "participant.artisanRef declares no parent and must never gain one here").not.toContain(
    "participant.artisanRef",
  );
});
