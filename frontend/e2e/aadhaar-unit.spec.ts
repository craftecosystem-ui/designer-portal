import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { aadhaarEnabled, aadhaarFeaturesOf } from "@/lib/aadhaar";

const read = (path: string) => readFileSync(join(__dirname, "..", path), "utf8");
const code = (path: string) =>
  read(path)
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/^\s*\/\/.*$/gm, "");

test.describe("the server's switches", () => {
  test("an account with no features key — an older server, or a cached session — sees nothing", () => {
    for (const user of [null, undefined, {}, { features: null }, { features: "on" }]) {
      expect(aadhaarEnabled(aadhaarFeaturesOf(user))).toBe(false);
    }
  });

  test("both switches off is off", () => {
    const off = aadhaarFeaturesOf({ features: { aadhaarOfflineVerification: false, aadhaarOnlineAuth: false } });
    expect(off).toEqual({ offline: false, online: false, ekyc: false });
    expect(aadhaarEnabled(off)).toBe(false);
  });

  test("each switch turns on only its own methods, and only a literal true counts", () => {
    expect(aadhaarFeaturesOf({ features: { aadhaarOfflineVerification: true } })).toEqual({
      offline: true,
      online: false,
      ekyc: false
    });
    expect(aadhaarFeaturesOf({ features: { aadhaarOnlineAuth: true, aadhaarOnlineEkyc: true } })).toEqual({
      offline: false,
      online: true,
      ekyc: true
    });
    expect(aadhaarFeaturesOf({ features: { aadhaarOfflineVerification: "true" } }).offline).toBe(false);
  });

  test("every Aadhaar component returns nothing before it draws anything while the switches are off", () => {
    const panel = read("components/aadhaar/AadhaarVerifyPanel.tsx");
    expect(panel).toContain("if (!enabled) return null;");
    const badge = read("components/aadhaar/AadhaarUserBadge.tsx");
    expect(badge).toContain("if (!aadhaarEnabled(aadhaarFeaturesOf(viewer))) return null;");
  });
});

test.describe("what the screens never say", () => {
  test("no Aadhaar copy mentions a method the deployment lacks", () => {
    const sources = [
      "lib/aadhaar.ts",
      "components/aadhaar/AadhaarVerifyPanel.tsx",
      "components/aadhaar/AadhaarUserBadge.tsx"
    ].map(code);
    const forbidden = [/coming soon/i, /not (yet )?available/i, /not built/i, /\bAUA\b/, /licen[cs]e/i, /not (yet )?supported/i];
    for (const source of sources) {
      for (const pattern of forbidden) expect(source).not.toMatch(pattern);
    }
  });
});
