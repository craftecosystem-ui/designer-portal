import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { cardCheck, cardShortCode, parseArtisanCard } from "@/lib/artisanCard";

type Vectors = {
  alphabet: string;
  shortCodes: { issuer: string; code: string; check: string; shortCode: string }[];
  parse: ({ input: string; expect: Record<string, unknown> } | { input: string; error: string })[];
  tags: { cases: { payload: string; issuer: string; code: string; keyVersion: number; tag: string }[] };
};

const VECTORS: Vectors = JSON.parse(readFileSync(join(__dirname, "../../shared/artisan-card-vectors.json"), "utf8"));

test("the check and the short code match the shared vectors", () => {
  for (const row of VECTORS.shortCodes) {
    expect(cardCheck(row.issuer, row.code)).toBe(row.check);
    expect(cardShortCode(row.issuer, row.code)).toBe(row.shortCode);
  }
});

test("every parse vector parses, or fails for the stated reason", () => {
  for (const row of VECTORS.parse) {
    const parsed = parseArtisanCard(row.input);
    if ("expect" in row) {
      expect(parsed, row.input).toEqual({ ok: true, card: row.expect });
    } else {
      expect(parsed, row.input).toEqual({ ok: false, reason: row.error });
    }
  }
});

test("every signed payload in the tag vectors parses to its parts (the client never checks the tag)", () => {
  for (const row of VECTORS.tags.cases) {
    expect(parseArtisanCard(row.payload)).toEqual({
      ok: true,
      card: { issuer: row.issuer, code: row.code, keyVersion: row.keyVersion, tag: row.tag, typed: false }
    });
  }
});
