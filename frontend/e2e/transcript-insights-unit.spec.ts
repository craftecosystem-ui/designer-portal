import { expect, test } from "@playwright/test";
import {
  cleanQuotes,
  cleanSummaryLines,
  editRows
} from "@/lib/transcriptInsights";

test("@qf:H1 the edit form keeps at most five summary lines", () => {
  expect(cleanSummaryLines(["1", " ", "2", "3", "4", "5", "6"])).toEqual(["1", "2", "3", "4", "5"]);
  expect(cleanSummaryLines(["x".repeat(500)])[0]).toHaveLength(400);
  expect(editRows(["a", "b"])).toEqual(["a", "b", "", "", ""]);
  expect(editRows(["1", "2", "3", "4", "5", "6"])).toHaveLength(5);
  expect(cleanQuotes([{ original: " ", english: "x", speaker: null }, { original: "a", english: "b", speaker: " " }])).toEqual([
    { original: "a", english: "b", speaker: null }
  ]);
});
