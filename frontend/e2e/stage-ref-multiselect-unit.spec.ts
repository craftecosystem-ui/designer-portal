import { expect, test } from "@playwright/test";

import {
  capListGrowth,
  referenceMultiOptions
} from "@/components/designworkshop/FieldInput";
import type { DwReferenceOption, DwReferencePayload } from "@/lib/designWorkshops";

function option(id: string, label: string, sublabel = ""): DwReferenceOption {
  return { id, label, sublabel, data: {} };
}

function answer(over: Partial<DwReferencePayload> = {}): DwReferencePayload {
  return {
    model: "Artisan",
    scope: "WORKSHOP",
    scopedToWorkshop: true,
    filtered: false,
    truncated: false,
    options: [],
    ...over
  };
}

const KAMLA = "cmsik2jg8000eh8xc1lcy661a";
const RAM = "cmsjb6qaq01ar4otfh1p0hm1a";

test("an id already on the field is drawn even when the answer no longer contains it", () => {
  const rows = referenceMultiOptions({
    payload: answer({ options: [option(KAMLA, "Kamla Devi", "Bagru")] }),
    values: [KAMLA, RAM]
  });
  expect(rows.map((row) => row.value)).toEqual([KAMLA, RAM]);
  expect(rows[1].label).toBe("Linked record cmsjb6qa");
  expect(rows[1].hint).toContain("already on this field");
});

test("what is already held survives first, whatever order the panel hands back", () => {
  const outcome = capListGrowth(["a2"], ["a3", "a2", "a4"], 2);
  expect(outcome.kept).toEqual(["a3", "a2"]);
  expect(outcome.refused).toEqual(["a4"]);
});

test("every held value survives the round trip, whichever shape it is", () => {
  const values = ["pit loom", "cmsik2jg8000eh8xc1lcy661a", "बुनाई"];
  const rows = referenceMultiOptions({ payload: answer(), values });
  expect(rows.map((row) => row.value)).toEqual(values);
});
