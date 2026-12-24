import { expect, test } from "@playwright/test";

import { dateOutsideBounds, parseTypedDate } from "@/components/forms/DateTimeField";
import { hasUnsavedWork } from "@/components/forms/ProcessForm";

test("a save that partly failed is not unsaved work", () => {
  expect(
    hasUnsavedWork({ saving: false, committed: true, signature: "typed", initialSignature: "" }),
    "a written record with a failed attachment is not work to be saved again"
  ).toBe(false);

  expect(hasUnsavedWork({ saving: false, committed: false, signature: "typed", initialSignature: "" })).toBe(true);
  expect(hasUnsavedWork({ saving: false, committed: false, signature: "same", initialSignature: "same" })).toBe(false);
  expect(hasUnsavedWork({ saving: true, committed: false, signature: "typed", initialSignature: "" })).toBe(false);
});

const STORED_START = "2026-03-12";
const STORED_END = "2026-03-14";

test("a date outside a bound is named as outside it, and says which bound", () => {
  const typed = parseTypedDate("16/03/2026");
  expect(typed, "16/03/2026 must parse — the refusal is about the bound, not the text").toBeTruthy();
  expect(dateOutsideBounds(typed as Date, undefined, STORED_END)).toBe("max");
  expect(dateOutsideBounds(parseTypedDate("18/03/2026") as Date, STORED_START, undefined)).toBeNull();
  expect(dateOutsideBounds(parseTypedDate("14/03/2026") as Date, undefined, STORED_END)).toBeNull();
  expect(dateOutsideBounds(parseTypedDate("12/03/2026") as Date, STORED_START, undefined)).toBeNull();
  expect(dateOutsideBounds(typed as Date, undefined, undefined)).toBeNull();
  expect(dateOutsideBounds(typed as Date, undefined, "")).toBeNull();
});
