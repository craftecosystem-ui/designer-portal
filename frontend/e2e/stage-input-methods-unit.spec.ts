import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { identityNumberField } from "@/components/designworkshop/stageFieldRoles";
import { joinNumbered, splitNumbered } from "@/components/forms/NumberedListInput";
import type { DwEntity, DwField } from "@/lib/designWorkshops";

const ROOT = join(__dirname, "..");

const SCHEMA = join(ROOT, "..", "android", "app", "src", "main", "assets", "design-workshop-schema.json");

test("the newline-joined string survives a round trip through the rows, blank rows dropped", () => {
  const stored = "Soak the cloth before printing\nDry it flat in shade";
  expect(splitNumbered(stored)).toEqual(["Soak the cloth before printing", "Dry it flat in shade"]);
  expect(joinNumbered(splitNumbered(stored))).toBe(stored);
  expect(joinNumbered(["Soak the cloth", "", "  ", "Dry it flat"])).toBe("Soak the cloth\nDry it flat");
  expect(splitNumbered(null)).toEqual([""]);
  expect(splitNumbered("")).toEqual([""]);
});

test("STANDING TRIPWIRE: the Pehchan capture resolves to the card box and not to the Aadhaar box", () => {
  const dump = JSON.parse(readFileSync(SCHEMA, "utf8")) as {
    stages: { entities: { key: string; fields: DwField[] }[] }[];
  };
  const participant = dump.stages
    .flatMap((stage) => stage.entities)
    .find((declared) => declared.key === "participant");
  expect(participant, "the registry no longer declares a participant entity").toBeTruthy();

  const entity = { key: "participant", fields: participant!.fields } as unknown as DwEntity;
  expect(identityNumberField(entity)?.key).toBe("artisanCardNo");

  const candidates = participant!.fields.filter(
    (spec) => !spec.deprecated && spec.type === "TEXT" && identityNumberField({ key: "x", fields: [spec] } as unknown as DwEntity)
  );
  expect(candidates.map((spec) => spec.key)).toEqual(["artisanCardNo", "aadhaarNumber"]);
});
