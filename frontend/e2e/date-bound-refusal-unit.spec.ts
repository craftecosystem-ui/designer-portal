import { expect, test } from "@playwright/test";

import { dateOutsideBounds, parseTypedDate } from "@/components/forms/DateTimeField";

test("an out-of-range date and half-typed text are different answers", () => {
  expect(parseTypedDate("16/03/202")).toBeUndefined();
  expect(parseTypedDate("31/02/2026")).toBeUndefined();
  const typed = parseTypedDate("16/03/2026");
  expect(typed).toBeTruthy();
  expect(dateOutsideBounds(typed as Date, undefined, "2026-03-14")).toBe("max");
});
