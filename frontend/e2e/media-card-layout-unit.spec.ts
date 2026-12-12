import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const ROOT = join(__dirname, "..");
const read = (relative: string) => readFileSync(join(ROOT, relative), "utf8").split("\r\n").join("\n");

const TRAY = "components/media/UploadTray.tsx";
const CARD = "components/media/MediaLightbox.tsx";

test("the fixed wrapper keeps the rung and the geometry the z-ladder was measured against", () => {
  expect(read(TRAY)).toContain('className="pointer-events-none fixed inset-x-0 bottom-0 z-40 px-4 pt-3"');
});

test("the card is a wrapping flex row, so its shape follows the container and not the viewport", () => {
  const card = read(CARD);
  expect(card).toContain(
    'className="flex min-w-0 cursor-pointer flex-wrap items-start gap-2 rounded-md border border-line-200 bg-field-50 p-2 transition hover:border-purple-300"'
  );
  expect(card).toContain("flex-[1_1_6rem]");
  expect(card).toContain("flex-[999_1_8rem]");
});
