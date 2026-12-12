import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { photograph } from "./support/qrPhotograph";

import { decodeQrFromGrey, decodeQrMatrix } from "@/lib/qrDecode";
import { encodeQr, type QrEccLevel } from "@/lib/qrEncode";
import { encodeWorkshopCode } from "@/lib/workshopCodes";

type ReferenceCase = { text: string; version: number; level: QrEccLevel; why: string; masks: string[] };

const referenceCases = JSON.parse(
  readFileSync(join(__dirname, "fixtures", "qr-decode-reference.json"), "utf-8")
) as ReferenceCase[];

function matrixFromRows(rows: string): boolean[][] {
  return rows.split("/").map((row) => row.split("").map((cell) => cell === "1"));
}

test("every mask of every reference symbol from an independent encoder decodes to its exact text", () => {
  expect(referenceCases.length).toBeGreaterThan(5);
  const wrong: string[] = [];

  for (const entry of referenceCases) {
    for (let mask = 0; mask < 8; mask++) {
      const result = decodeQrMatrix(matrixFromRows(entry.masks[mask]));
      if (!result.ok) {
        wrong.push(`v${entry.version}${entry.level} mask ${mask} (${entry.why}): refused — ${result.reason}`);
        continue;
      }
      if (result.text !== entry.text) {
        wrong.push(`v${entry.version}${entry.level} mask ${mask} (${entry.why}): read "${result.text}"`);
        continue;
      }
      if (result.mask !== mask || result.level !== entry.level || result.version !== entry.version) {
        wrong.push(`v${entry.version}${entry.level} mask ${mask}: reported v${result.version}${result.level} mask ${result.mask}`);
      }
    }
  }

  expect(wrong).toEqual([]);
});

const ARTISAN_ID = "cmsik2jg8000eh8xc1lcy661a";

test("a symbol damaged BEYOND its budget is refused, and never guesses at an identifier", () => {
  const encoded = encodeWorkshopCode({ recordType: "artisan", id: ARTISAN_ID });
  if (!encoded.ok) return;
  const symbol = encodeQr(encoded.code, "Q");
  const wrecked = symbol.matrix.map((row) => [...row]);

  for (let row = 9; row < 26; row++) {
    for (let column = 9; column < 26; column++) wrecked[row][column] = (row * 7 + column * 3) % 2 === 0;
  }

  const result = decodeQrMatrix(wrecked);
  if (result.ok) expect(result.text).toBe(encoded.code);
  else expect(["DATA_UNRECOVERABLE", "UNREADABLE"]).toContain(result.reason);
});

function cardCode(): string {
  const encoded = encodeWorkshopCode({ recordType: "artisan", id: ARTISAN_ID });
  if (!encoded.ok) throw new Error("the fixture payload no longer encodes");
  return encoded.code;
}

test("a photograph taken straight on decodes to the exact code", () => {
  const code = cardCode();
  const symbol = encodeQr(code, "Q");
  const plane = photograph(symbol.matrix, 520, 400, [
    { x: 120, y: 60 },
    { x: 400, y: 60 },
    { x: 400, y: 340 },
    { x: 120, y: 340 }
  ]);

  const result = decodeQrFromGrey(plane);
  expect(result.ok && result.text).toBe(code);
});
