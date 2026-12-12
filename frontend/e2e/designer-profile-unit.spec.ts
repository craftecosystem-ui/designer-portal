import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import {
  DESIGNER_PROFILE_LABELS,
  DESIGNER_PROFILE_REQUIRED_FIELDS
} from "@/components/designers/profileCopy";
import { canSeeDataTile, routeGuardFor } from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const FRONTEND = join(__dirname, "..");
const REPO = join(FRONTEND, "..");

const FORM = "components/designers/DesignerProfileForm.tsx";
const SCHEMA = join(REPO, "backend", "app", "schemas", "designers.py");

const read = (relative: string) => readFileSync(join(FRONTEND, relative), "utf8").split("\r\n").join("\n");
const readAbsolute = (path: string) => readFileSync(path, "utf8").split("\r\n").join("\n");

const user = (role: UserRole): User => ({ id: "u1", email: "a@b.c", name: "A", role } as User);

const ROLES: UserRole[] = [
  "MASTER_ADMIN",
  "ADMIN",
  "MINISTRY_ADMIN",
  "REGIONAL_DIRECTOR",
  "ASSISTANT_DIRECTOR",
  "PROFESSOR",
  "INSPECTOR",
  "DESIGNER",
  "RESEARCHER",
  "FIELD_CONTRIBUTOR",
  "CROWDSOURCE_VOLUNTEER"
];

function stripComments(source: string): string {
  let out = "";
  let i = 0;
  let stringChar: string | null = null;

  while (i < source.length) {
    const c = source[i];
    const next = source[i + 1];

    if (stringChar) {
      out += c;
      if (c === "\\") {
        out += next ?? "";
        i += 2;
        continue;
      }
      if (c === stringChar) stringChar = null;
      i += 1;
      continue;
    }
    if (c === '"' || c === "'" || c === "`") {
      stringChar = c;
      out += c;
      i += 1;
      continue;
    }
    if (c === "/" && next === "/") {
      while (i < source.length && source[i] !== "\n") i += 1;
      continue;
    }
    if (c === "/" && next === "*") {
      i += 2;
      while (i < source.length && !(source[i] === "*" && source[i + 1] === "/")) i += 1;
      i += 2;
      continue;
    }
    out += c;
    i += 1;
  }
  return out;
}

const FORM_CODE = stripComments(read(FORM));

test.describe("the mandatory fields", () => {

  test("the server refuses the same four columns, in the same words", () => {
    const schema = readAbsolute(SCHEMA);
    const table = schema.slice(schema.indexOf("REQUIRED_PROFILE_COLUMNS"), schema.indexOf("class DesignerRosterCreate"));
    for (const field of DESIGNER_PROFILE_REQUIRED_FIELDS) {
      expect(table, `the server does not name ${field} as mandatory`).toContain(
        `"${field}": "${DESIGNER_PROFILE_LABELS[field]}"`
      );
    }
    expect(schema).toContain('@field_validator("displayName", "qualification", "phone", "email")');
    expect((table.match(/^\s{4}"[A-Za-z]+": "/gm) ?? []).length).toBe(DESIGNER_PROFILE_REQUIRED_FIELDS.length);
    expect(schema).toContain("email: EmailStr | None = None");
  });
});

const TILE_OFFERED: Record<UserRole, boolean> = {
  MASTER_ADMIN: true,
  ADMIN: true,
  MINISTRY_ADMIN: true,
  REGIONAL_DIRECTOR: true,
  ASSISTANT_DIRECTOR: true,
  PROFESSOR: true,
  RESEARCHER: true,
  INSPECTOR: false,
  DESIGNER: false,
  FIELD_CONTRIBUTOR: false,
  CROWDSOURCE_VOLUNTEER: false
};

test.describe("the Data tile", () => {
  test("every tier gets the answer the owner asked for", () => {
    expect(ROLES.map((role) => ({ role, tile: canSeeDataTile(user(role)) }))).toEqual(
      ROLES.map((role) => ({ role, tile: TILE_OFFERED[role] }))
    );

    expect(canSeeDataTile(null)).toBe(false);
    expect(canSeeDataTile(undefined)).toBe(false);
  });

  test("nothing about this is a route guard", () => {
    expect(routeGuardFor("/data")?.gate).toBe("require_dataset_downloader");
    expect(routeGuardFor("/search"), "/search must stay open — its endpoints are").toBeNull();
  });
});

test.describe("the designer's address, once it can be formatted", () => {

  test("the ceiling the box prints is the ceiling the server applies", () => {
    expect(FORM_CODE).toMatch(/<RichTextField[\s\S]*?maxLength=\{MAX\.addressLine\}/);
    expect(FORM_CODE).toContain("addressLine: 300");

    const schema = readAbsolute(SCHEMA);
    expect(schema).toContain("ADDRESS_LINE_PLAIN_MAX = 300");
    expect(
      schema,
      "the raw string must have a bound of its own — without one, a client bug can post a novel " +
        "into a profile column"
    ).toContain("max_length=ADDRESS_LINE_STORED_MAX");
  });
});
