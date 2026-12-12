import { expect, test } from "@playwright/test";

import { safeDocumentFileName } from "@/components/richtext/MarkdownDocument";
import { plainFromStoredRichText } from "@/components/richtext/storedRichText";
import { PORTAL } from "@/lib/namingPortal";

test.describe("plainFromStoredRichText", () => {

  test("an answer that merely starts with a brace is somebody's typing, not a document", () => {
    expect(plainFromStoredRichText("{not a document}")).toBe("{not a document}");
  });
});

test.describe("safeDocumentFileName", () => {
  test("strips the characters Windows refuses outright", () => {
    expect(safeDocumentFileName('a/b\\c:d*e?f"g<h>i|j', "md")).toBe(`${PORTAL}_A-B-C-D-E-F-G-H-I-J_Transcript.md`);
  });

  test("caps the length and stays ASCII, because several filesystems cap a segment at 255 BYTES", () => {
    const long = safeDocumentFileName("क".repeat(500), "md");
    expect(long.length).toBeLessThanOrEqual(150);
    expect(/^[\x21-\x7e]+$/.test(long)).toBe(true);
  });

  test("a name that reduces to nothing still produces a usable file", () => {
    expect(safeDocumentFileName("???", "md")).toBe(`${PORTAL}_Transcript.md`);
    expect(safeDocumentFileName("", "md")).toBe(`${PORTAL}_Transcript.md`);
  });
});
