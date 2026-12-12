import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { MODEL_FORMATS } from "@/lib/modelFormats";

// @ts-ignore — a plain .mjs helper shared with the bundling script
import { modelViewerSourceHash } from "../scripts/model-viewer-source-hash.mjs";

const FRONTEND = join(__dirname, "..");
const ANDROID_MAIN = join(FRONTEND, "..", "android", "app", "src", "main");

test.describe("the handset draws the same viewer", () => {
  const bundle = readFileSync(join(ANDROID_MAIN, "assets", "model-viewer", "viewer.js"), "utf8");
  const header = bundle.slice(0, bundle.indexOf("\n"));

  test("the bundle was built from the current sources — re-run scripts/build-android-model-viewer.mjs if not", () => {
    expect(header).toContain(`sources@${modelViewerSourceHash(FRONTEND)}`);
  });

  test("the handset's model format list is the web's", () => {
    const kotlin = readFileSync(
      join(ANDROID_MAIN, "java", "com", "designprototype", "workshop", "ui", "designworkshop", "DwModelViewer.kt"),
      "utf8"
    );
    const declared = /DW_MODEL_FORMATS: List<String> = listOf\(([^)]*)\)/.exec(kotlin)?.[1] ?? "";
    expect([...declared.matchAll(/"([a-z0-9]+)"/g)].map((match) => match[1])).toEqual([...MODEL_FORMATS]);
  });
});
