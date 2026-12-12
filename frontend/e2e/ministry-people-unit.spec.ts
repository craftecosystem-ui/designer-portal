import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const ROOT = join(__dirname, "..");
const REPO = join(ROOT, "..");
const read = (relative: string) => readFileSync(join(ROOT, relative), "utf8");
const readRepo = (relative: string) => readFileSync(join(REPO, relative), "utf8");

function stripComments(source: string): string {
  return source.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
}

const LIB = read("lib/ministryDashboard.ts");
const LIB_CODE = stripComments(LIB);
const ROUTES = readRepo("backend/app/api/routes/ministry_dashboard.py");

const PEOPLE_PAGE_TYPE = (() => {
  const match = /export type RegisterPeoplePage = PageResult<RegisterPerson> & \{([\s\S]*?)\n\};/.exec(LIB_CODE);
  expect(match, "`RegisterPeoplePage` is gone or was renamed").not.toBeNull();
  return match![1];
})();

test.describe("the envelope the server sends is the envelope the client declares", () => {
  test("the per-route extras are declared too", () => {
    for (const key of [
      "feedbackRead",
      "feedbackNote",
      "feedbackFiledTotal",
      "unpostedAccountsTruncated",
      "rosterRepresentation",
      "rosterRepresentationNote"
    ]) {
      expect(ROUTES, `the route no longer sends \`${key}\`; update this list deliberately`).toContain(`"${key}"`);
      expect(PEOPLE_PAGE_TYPE, `the server sends \`${key}\` and the client type omits it`).toContain(key);
    }
    for (const key of ["workshopsCreated", "workshopsNamedOn", "byCapacity", "unknownCapacity", "feedbackFiled", "sendBacks"]) {
      expect(ROUTES).toContain(`"${key}"`);
      expect(LIB_CODE, `\`${key}\` is on a person row and the client type omits it`).toContain(key);
    }
  });

  test("the three paths the client asks for are the three the router declares", () => {
    const declared = [...ROUTES.matchAll(/@router\.get\("\/(designers|officers|inspectors)"\)/g)].map(
      (match) => match[1]
    );
    expect(declared.sort()).toEqual(["designers", "inspectors", "officers"]);
    expect(LIB_CODE).toContain('export type PeopleKind = "designers" | "officers" | "inspectors"');
    expect(LIB_CODE).toContain("`/ministry-dashboard/${kind}${registerQuery(params)}`");
  });
});
