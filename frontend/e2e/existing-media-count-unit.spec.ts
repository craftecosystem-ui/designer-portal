import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const SOURCE = () =>
  readFileSync(join(__dirname, "..", "components", "media", "ExistingMedia.tsx"), "utf8");

test("the number of attached files comes from the server, not from the page that was fetched", () => {
  const source = SOURCE();
  const sentence = source
    .split(/\r?\n/)
    .find((line) => line.includes("already attached. Audio transcripts"));
  expect(sentence, "the rendered sentence not found — has the panel been reworded?").toBeTruthy();

  expect(sentence ?? "", "print the count the server reported").toContain("{total} file");
  expect(sentence ?? "", "items.length is a page size, not a number of attachments").not.toContain(
    "{items.length} file"
  );

  expect(source, "PageResult.total is what makes the sentence true").toContain("serverTotal = result.total");
});
