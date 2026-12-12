import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const ROOT = join(__dirname, "..");
const read = (rel: string) => readFileSync(join(ROOT, rel), "utf8");

test("the coverage bundle reaches for no tile server and no mapping library", () => {
  const dir = join(ROOT, "components/map/coverage");
  const files = [...readdirSync(dir).map((f) => `components/map/coverage/${f}`), "components/map/shapeGeometry.ts"];
  for (const file of files) {
    const text = read(file);
    expect(text, file).not.toMatch(/maplibre|maptiler|mapbox|leaflet|googleapis|tile\.openstreetmap/i);
  }
});
