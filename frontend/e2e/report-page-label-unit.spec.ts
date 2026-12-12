import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const ROOT = join(__dirname, "..");
const read = (relative: string) => readFileSync(join(ROOT, relative), "utf8").split("\r\n").join("\n");

const SHEET = "components/designworkshop/report/ReportSheet.tsx";

test("the sheet's accessible name carries the same two numbers the foot prints", () => {
  expect(read(SHEET)).toContain("`Page ${sheet.pageNumber} of ${sheets.length}`");
});
