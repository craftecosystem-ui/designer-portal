import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { artisanCardPdfPath, maskedLast4, qrImageSrc } from "@/lib/artisanCardApi";

const read = (path: string) => readFileSync(join(__dirname, "..", path), "utf8");
const PANEL = read("components/artisans/ArtisanCardPanel.tsx");

test("Print card and Print A6 ask the single-card PDF route at the two sizes", () => {
  expect(artisanCardPdfPath("a1", "id1", true)).toBe("/artisans/a1/card.pdf?size=id1&photo=1&source=WEB");
  expect(artisanCardPdfPath("a 1", "a6", false)).toBe("/artisans/a%201/card.pdf?size=a6&photo=0&source=WEB");
});

test("the QR is shown as an image of the server's SVG, and the face masks the Aadhaar", () => {
  expect(qrImageSrc('<svg a="1"/>')).toBe("data:image/svg+xml;charset=utf-8,%3Csvg%20a%3D%221%22%2F%3E");
  expect(PANEL).not.toContain("dangerouslySetInnerHTML");
  expect(maskedLast4("9012")).toBe("XXXX XXXX 9012");
  expect(maskedLast4(null)).toBeNull();
});
