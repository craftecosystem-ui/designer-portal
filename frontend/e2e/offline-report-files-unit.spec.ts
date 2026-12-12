import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";

import { expect, test } from "@playwright/test";
import JSZip from "jszip";

import type { OfflineReportInput } from "@/lib/offlineReport/assemble";
import type { Registry } from "@/lib/offlineReport/builder";
import type { LoadedImage } from "@/lib/offlineReport/docx";
import { generateOfflineFile, type OfflineWriters } from "@/lib/offlineReport/generate";
import type { PdfMakeLike } from "@/lib/offlineReport/pdf";

const ROOT = join(__dirname, "..", "..");
const fixture = JSON.parse(readFileSync(join(ROOT, "shared", "report-parity", "workshop.json"), "utf8")) as OfflineReportInput;
const registry = JSON.parse(
  readFileSync(join(ROOT, "android", "app", "src", "main", "assets", "design-workshop-schema.json"), "utf8")
) as Registry;
const FONTS = join(__dirname, "..", "public", "report-fonts");

const PIXEL: LoadedImage = {
  data: new Uint8Array(
    Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64")
  ),
  type: "png",
  widthPx: 1,
  heightPx: 1
};

function writers(fonts: (file: string) => ArrayBuffer | null = (file) => readFileSync(join(FONTS, file)).buffer as ArrayBuffer): OfflineWriters & {
  dropped: string[];
} {
  const dropped: string[] = [];
  return {
    dropped,
    loadImage: async (image) => (image.source.endsWith("13") ? null : PIXEL),
    rasterise: async () => PIXEL,
    pdfmake: async () => {
      const require = createRequire(__filename);
      const pdfmake = require("pdfmake") as PdfMakeLike & {
        setUrlAccessPolicy(policy: () => boolean): void;
        setLocalAccessPolicy(policy: () => boolean): void;
      };
      pdfmake.setUrlAccessPolicy(() => false);
      pdfmake.setLocalAccessPolicy(() => false);
      return pdfmake;
    },
    fontSource: async (file) => {
      try {
        return fonts(file);
      } catch {
        return null;
      }
    }
  };
}

const NOW = new Date("2026-10-10T09:30:00Z");

test("the .docx is a Word document carrying the workshop's text, in both scripts", async () => {
  const file = await generateOfflineFile(registry, fixture, "DOCX", { includeTranscripts: true }, writers(), NOW);
  expect(file.fileName).toBe("DesignWorkshop_Workshop_2026-10-10_Barpali_Sambalpuri-Ikat_DW-OD-2026-014_Report.docx");
  const zip = await JSZip.loadAsync(await file.blob.arrayBuffer());
  const xml = await zip.file("word/document.xml")!.async("string");
  expect(xml).toContain("Sambalpuri ikat design workshop");
  expect(xml).toContain("ସମ୍ବଲପୁରୀ ଇକତ");
  expect(xml).toContain("Annexure — Recordings and transcripts");
  expect(xml).toContain("₹ 1,20,000.00");
  const footers = await Promise.all(
    Object.keys(zip.files)
      .filter((name) => /word\/footer\d*\.xml$/.test(name))
      .map((name) => zip.file(name)!.async("string"))
  );
  expect(footers.join("")).toContain("NUMPAGES");
  expect(Object.keys(zip.files).some((name) => name.startsWith("word/media/"))).toBe(true);
  expect(file.warnings.join(" ")).toContain("1 photograph is not on this device");
});

test("the .pdf has pages and embeds the Noto faces the document's scripts need", async () => {
  const file = await generateOfflineFile(registry, fixture, "PDF", {}, writers(), NOW);
  const bytes = Buffer.from(await file.blob.arrayBuffer());
  expect(bytes.subarray(0, 5).toString("latin1")).toBe("%PDF-");
  const text = bytes.toString("latin1");
  const pages = (text.match(/\/Type \/Page\b/g) ?? []).length;
  expect(pages).toBeGreaterThan(8);
  expect(text).toContain("NotoSans");
  expect(text).toContain("NotoSansOriya");
  expect(file.warnings.join(" ")).not.toContain("empty boxes");
});

test("with no Latin face on the device the .pdf is refused in words, and the .docx still works", async () => {
  const none = writers(() => {
    throw new Error("absent");
  });
  await expect(generateOfflineFile(registry, fixture, "PDF", {}, none, NOW)).rejects.toThrow(/The Word document can be/);
  const docx = await generateOfflineFile(registry, fixture, "DOCX", {}, none, NOW);
  expect(docx.blob.size).toBeGreaterThan(1000);
});
