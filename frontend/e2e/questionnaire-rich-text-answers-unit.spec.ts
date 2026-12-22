import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { appendDictatedPhrase } from "@/components/richtext/dictatedValue";
import {
  appendDictatedToStored,
  decodeStoredRichText,
  plainFromStoredRichText
} from "@/components/richtext/storedRichText";
import { fromStored } from "@/lib/richText";

const BOLDED = JSON.stringify({
  blocks: [
    {
      kind: "PARAGRAPH",
      spans: [
        { text: "The warp is dressed with " },
        { text: "handspun", marks: ["BOLD"] },
        { text: " cotton." }
      ]
    }
  ]
});
const BOLDED_PLAIN = "The warp is dressed with handspun cotton.";
const PHRASE = "It is sized with rice starch.";

const blocksOf = (stored: string) => fromStored(decodeStoredRichText(stored)).blocks;
const textOf = (stored: string, index: number) =>
  blocksOf(stored)[index].spans.map((span) => span.text).join("");

test("a transcript over a formatted answer stays a document, and is never a concatenation", () => {
  const merged = appendDictatedToStored(BOLDED, PHRASE);

  expect(merged).not.toBe(appendDictatedPhrase(BOLDED, PHRASE));
  expect(merged).not.toContain(`}]} ${PHRASE}`);

  expect(typeof decodeStoredRichText(merged)).toBe("object");
  expect(plainFromStoredRichText(merged)).toBe(`${BOLDED_PLAIN}\n${PHRASE}`);
});

test("the machine's words land in their own paragraph, never inside what the researcher built", () => {
  const merged = appendDictatedToStored(BOLDED, PHRASE);

  expect(blocksOf(merged).map((block) => block.kind)).toEqual(["PARAGRAPH", "PARAGRAPH"]);
  expect(textOf(merged, 0)).toBe(BOLDED_PLAIN);
  expect(textOf(merged, 1)).toBe(PHRASE);
});

test("prose is appended byte for byte, and never parsed and rewritten", () => {
  const typed = "Weaves on a pit loom.\n\n  Trained by his father.  \n";
  expect(appendDictatedToStored(typed, PHRASE)).toBe(appendDictatedPhrase(typed, PHRASE));
  expect(appendDictatedToStored(typed, PHRASE)).toBe(typed + PHRASE);
});

test("an empty box, a null column and a brace that is only typing all stay prose", () => {
  expect(appendDictatedToStored("", PHRASE)).toBe(PHRASE);
  expect(appendDictatedToStored(null, PHRASE)).toBe(PHRASE);
  expect(appendDictatedToStored(undefined, PHRASE)).toBe(PHRASE);
  expect(appendDictatedToStored("{he charges 400 per metre}", PHRASE)).toBe(
    `{he charges 400 per metre} ${PHRASE}`
  );
});

test("a dictated sentence is never filed under a photograph", () => {
  const withPhoto = JSON.stringify({
    blocks: [
      { kind: "PARAGRAPH", spans: [{ text: "Motif study." }] },
      { kind: "IMAGE", media: "med-1", spans: [{ text: "Block four." }] }
    ]
  });

  const merged = appendDictatedToStored(withPhoto, PHRASE);

  expect(blocksOf(merged).map((block) => block.kind)).toEqual(["PARAGRAPH", "IMAGE", "PARAGRAPH"]);
  expect(textOf(merged, 1)).toBe("Block four.");
  expect(textOf(merged, 2)).toBe(PHRASE);
});

const plainVectors = (
  JSON.parse(readFileSync(join(__dirname, "..", "..", "shared", "rich-text-vectors.json"), "utf8")) as {
    plain: { case: string; stored: string; plain: string }[];
  }
).plain;

for (const row of plainVectors) {
  test(`stored rich text reads as plain text: ${row.case}`, () => {
    expect(plainFromStoredRichText(row.stored)).toBe(row.plain);
  });
}
