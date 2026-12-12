import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const ROOT = join(__dirname, "..");
const read = (relative: string) => readFileSync(join(ROOT, relative), "utf8");

function stripComments(source: string): string {
  return source.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
}

const PICKER = read("components/questionnaires/InstrumentPicker.tsx");
const PICKER_CODE = stripComments(PICKER);
const ANSWER = read("app/(protected)/questionnaires/[id]/answer/page.tsx");
const ANSWER_CODE = stripComments(ANSWER);

test.describe("the instrument picker", () => {
  test("offers the shared artisan instrument under a value that is not an id", () => {
    expect(PICKER_CODE).toContain('export const SHARED_INSTRUMENT = "shared"');
    expect(PICKER_CODE).toContain("export const SHARED_INSTRUMENT_LABEL");
  });

  test("the shared instrument is drawn apart from the designer's own forms", () => {
    expect(PICKER_CODE).toContain('group: "Your questionnaires"');
    const sharedRow = /value: SHARED_INSTRUMENT,[\s\S]{0,400}?\},/.exec(PICKER_CODE);
    expect(sharedRow).not.toBeNull();
    expect(sharedRow![0], "the shared instrument was filed under the designer's own forms").not.toContain("group:");
  });
});

test.describe("the answer screen's picker", () => {

  test("the shared instrument goes to the singular route, which is where it lives", () => {
    expect(ANSWER_CODE).toContain(
      'router.push(exit.target === SHARED_INSTRUMENT ? "/questionnaire" : `/questionnaires/${exit.target}/answer`)'
    );
    expect(ANSWER_CODE).not.toContain("/questionnaires/shared");
  });
});
