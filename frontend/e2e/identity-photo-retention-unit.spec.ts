import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { photographWasNotStored, type DwIdentityOcrResult } from "@/lib/designWorkshops";
import { CARD_READ_ONLINE, DW_IDENTITY_RETENTION_PATH, DW_PHOTO_RETENTION_DEFAULT } from "@/lib/identityPhotoRetention";

const BACKEND = join(__dirname, "..", "..", "backend");
const IDENTITY_OCR_PY = readFileSync(join(BACKEND, "app", "services", "identity_ocr.py"), "utf8");
const DESIGN_WORKSHOP_ROUTES_PY = readFileSync(
  join(BACKEND, "app", "api", "routes", "design_workshops.py"),
  "utf8"
);

test("the safe default is the same word on both sides of the wire", () => {
  expect(IDENTITY_OCR_PY).toContain('DISCARD = "DISCARD"');
  expect(IDENTITY_OCR_PY).toContain('STORE = "STORE"');
  expect(DW_PHOTO_RETENTION_DEFAULT).toBe("DISCARD");
});

test("the route that deletes the photograph is the route the server declares", () => {
  expect(DESIGN_WORKSHOP_ROUTES_PY).toContain('@router.post("/ocr/identity/retention")');
  expect(DESIGN_WORKSHOP_ROUTES_PY).toContain('router = APIRouter(prefix="/design-workshops"');
  expect(DW_IDENTITY_RETENTION_PATH).toBe("/design-workshops/ocr/identity/retention");
});

test("both card readers say where the photograph may go before it is read", () => {
  expect(CARD_READ_ONLINE).toContain("our server, which may pass it to Google or OpenAI");
  for (const [file, button] of [["forms/IdentityCardCapture.tsx", "Photograph the card\n"], ["designworkshop/IdentityCardReader.tsx", "readable.map("]]) {
    const source = readFileSync(join(__dirname, "..", "components", file), "utf8").replace(/\r\n/g, "\n");
    const said = source.indexOf("{CARD_READ_ONLINE}");
    expect(said, file).toBeGreaterThan(0);
    expect(source.indexOf(button), file).toBeGreaterThan(said);
  }
});

test("only an explicit false means the photograph was not stored", () => {
  expect(photographWasNotStored({ photograph: { stored: false } })).toBe(true);

  expect(photographWasNotStored({} as DwIdentityOcrResult)).toBe(false);
  expect(photographWasNotStored({ photograph: null })).toBe(false);
  expect(photographWasNotStored({ photograph: {} })).toBe(false);
  expect(photographWasNotStored({ photograph: { stored: null } })).toBe(false);
  expect(photographWasNotStored({ photograph: { stored: true } })).toBe(false);
});
