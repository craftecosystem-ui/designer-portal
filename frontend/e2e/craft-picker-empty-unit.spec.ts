import { expect, test } from "@playwright/test";

import { workshopListNotice } from "@/lib/workshopOptions";

test("a failed craft read says it could not load", () => {
  const failed = workshopListNotice(
    { kind: "failed" },
    { table: "field", noun: "crafts", scoped: false, accessList: false, online: true }
  );
  expect(failed).toContain("could not be loaded");
});
