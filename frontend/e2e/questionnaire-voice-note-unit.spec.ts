import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { safeDocumentFileName } from "@/components/richtext/MarkdownDocument";
import { plainFromStoredRichText } from "@/components/richtext/storedRichText";
import { PORTAL } from "@/lib/namingPortal";

const read = (...parts: string[]) => readFileSync(join(__dirname, "..", ...parts), "utf8");

const TRANSCRIPT_BLOCK = read("components", "media", "TranscriptBlock.tsx");

test("the transcript surface mounts the shared document component", () => {
  expect(TRANSCRIPT_BLOCK, "TranscriptBlock mounts MarkdownDocument").toContain("<MarkdownDocument");
});

test.describe("plainFromStoredRichText", () => {
  test("an ordinary typed answer is returned untouched", () => {
    expect(plainFromStoredRichText("She dyes the warp before the loom is dressed.")).toBe(
      "She dyes the warp before the loom is dressed."
    );
  });

  test("a formatted answer is flattened to its words", () => {
    const doc = JSON.stringify({ blocks: [{ kind: "paragraph", spans: [{ text: "Bagru", marks: ["bold"] }] }] });
    expect(plainFromStoredRichText(doc)).toBe("Bagru");
  });

  test("an answer that merely starts with a brace is somebody's typing, not a document", () => {
    expect(plainFromStoredRichText("{not a document}")).toBe("{not a document}");
  });

  test("an unanswered question is an empty string, so callers keep their own blank wording", () => {
    expect(plainFromStoredRichText(null)).toBe("");
    expect(plainFromStoredRichText(undefined)).toBe("");
  });
});

test.describe("safeDocumentFileName", () => {
  test("strips the characters Windows refuses outright", () => {
    expect(safeDocumentFileName('a/b\\c:d*e?f"g<h>i|j', "md")).toBe(`${PORTAL}_A-B-C-D-E-F-G-H-I-J_Transcript.md`);
  });

  test("collapses whitespace rather than leaving it in a file name", () => {
    expect(safeDocumentFileName("Section D  RAW   MATERIALS", "md")).toBe(`${PORTAL}_Section-D-RAW-Materials_Transcript.md`);
  });

  test("never leads or trails with a separator", () => {
    expect(safeDocumentFileName("  ?leading and trailing?  ", "md")).toBe(`${PORTAL}_Leading-And-Trailing_Transcript.md`);
  });

  test("caps the length and stays ASCII, because several filesystems cap a segment at 255 BYTES", () => {
    const long = safeDocumentFileName("क".repeat(500), "md");
    expect(long.length).toBeLessThanOrEqual(150);
    expect(/^[\x21-\x7e]+$/.test(long)).toBe(true);
  });

  test("a clip already named by the convention keeps its name, with What Transcript", () => {
    expect(safeDocumentFileName(`${PORTAL}_Interview_2026-07-01_1824_Giriraj_Recording_D-Q03.m4a-transcript`, "md")).toBe(
      `${PORTAL}_Interview_2026-07-01_1824_Giriraj_Transcript_D-Q03.md`
    );
  });

  test("a name that reduces to nothing still produces a usable file", () => {
    expect(safeDocumentFileName("???", "md")).toBe(`${PORTAL}_Transcript.md`);
    expect(safeDocumentFileName("", "md")).toBe(`${PORTAL}_Transcript.md`);
  });
});
