import { expect, test } from "@playwright/test";

import { remainingOptions } from "@/components/designworkshop/bulkPick";

test("an All press adds only what is not on the list, once each, in the list's order", () => {
  const options = [{ id: "a" }, { id: "b" }, { id: "c" }, { id: "b" }, { id: "" }];
  expect(remainingOptions(options, ["a"]).map((option) => option.id)).toEqual(["b", "c"]);
  expect(remainingOptions(options, ["a", "b", "c"])).toEqual([]);
});
