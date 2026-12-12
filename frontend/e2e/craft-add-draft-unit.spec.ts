import { expect, test } from "@playwright/test";

import { reviewEditableFields } from "@/components/review/reviewEditFields";

test.describe("no typed craft on the review edit or on stage 1", () => {
  test("a product's and a tool's craft are shown read-only in review edit", () => {
    for (const kind of ["product", "tool"]) {
      const craft = reviewEditableFields(kind).find((field) => field.key === "craftName");
      expect(craft, kind).toEqual({ key: "craftName", label: "Craft", readOnly: true });
    }
  });
});
