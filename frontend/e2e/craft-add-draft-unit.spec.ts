import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { reviewRecordTarget } from "@/components/crafts/CraftReviewQueue";
import { DW_CRAFT_NAME_FROM_LIST, stageCraftNameLocked } from "@/components/designworkshop/FieldInput";
import { reviewEditableFields } from "@/components/review/reviewEditFields";
import { addCraftHref, safeReturnPath } from "@/lib/craftAddDraft";
import type { DwField } from "@/lib/designWorkshops";

const ROOT = join(__dirname, "..");
const read = (rel: string) => readFileSync(join(ROOT, rel), "utf8").replace(/\r\n/g, "\n");

test.describe("Add it to the list saves the form's draft first", () => {
  test("only a same-origin path is a place to come back to", () => {
    expect(safeReturnPath("/artisans/new")).toBe("/artisans/new");
    expect(safeReturnPath("/tools/abc/edit?focus=craft")).toBe("/tools/abc/edit?focus=craft");
    expect(safeReturnPath("//evil.example")).toBeNull();
    expect(safeReturnPath("/\\evil.example")).toBeNull();
    expect(safeReturnPath("https://evil.example")).toBeNull();
    expect(safeReturnPath(null)).toBeNull();
  });

  test("the link to /crafts carries where to come back to", () => {
    expect(addCraftHref("/crafts?new=Ajrakh", "/artisans/new")).toBe("/crafts?new=Ajrakh&return=%2Fartisans%2Fnew");
  });
});

test.describe("no typed craft on the review edit or on stage 1", () => {
  test("a product's and a tool's craft are shown read-only in review edit", () => {
    for (const kind of ["product", "tool"]) {
      const craft = reviewEditableFields(kind).find((field) => field.key === "craftName");
      expect(craft, kind).toEqual({ key: "craftName", label: "Craft", readOnly: true });
    }
    expect(read("components/review/ReviewEditPanel.tsx")).toContain(".filter((field) => !field.readOnly)");
  });

  test("stage 1's craft name is read-only wherever its entity carries a craft link", () => {
    const craftName = { key: "craftName" } as DwField;
    const craftRef = { key: "craftRef", refModel: "Craft" } as DwField;
    expect(stageCraftNameLocked({ fields: [craftName, craftRef] }, craftName)).toBe(true);
    expect(stageCraftNameLocked({ fields: [craftName] }, craftName)).toBe(false);
    const android = readFileSync(
      join(ROOT, "..", "android", "app", "src", "main", "java", "com", "designprototype", "workshop", "ui", "designworkshop", "FieldRenderer.kt"),
      "utf8"
    );
    expect(android).toContain(`DW_CRAFT_NAME_FROM_LIST = "${DW_CRAFT_NAME_FROM_LIST}"`);
  });
});

test.describe("Needs review lists the records whose craft was typed", () => {
  test("each record opens where its craft is picked", () => {
    expect(reviewRecordTarget("artisan", "a1")).toEqual({ noun: "Artisan", href: "/artisans/a1/edit" });
    expect(reviewRecordTarget("productdocumentation", "p1")?.href).toBe("/products/p1/edit");
    expect(reviewRecordTarget("tooldocumentation", "t1")?.href).toBe("/tools/t1/edit");
    expect(reviewRecordTarget("designworkshop", "d1")?.href).toBe("/design-workshops/d1/edit");
    expect(reviewRecordTarget("annualplanentry", "e1")?.href).toBe("/annual-plan");
    expect(reviewRecordTarget("somethingelse", "x")).toBeNull();
  });

  test("the queue reads the server's review list and offers Pick craft", () => {
    const queue = read("components/crafts/CraftReviewQueue.tsx");
    expect(queue).toContain('apiFetch<CraftReviewQueueAnswer>("/crafts/review")');
    expect(queue).toContain("Pick craft");
    expect(queue).toContain("Every craft is on the list.");
  });
});
