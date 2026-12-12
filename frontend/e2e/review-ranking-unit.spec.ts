import { expect, test } from "@playwright/test";

import {
  arrangeRows
} from "@/components/sketches/reviewRanking";
import type { DwRow } from "@/lib/designWorkshops";

test("an order becomes stage rows: rearranged, every row stamped, nothing else touched", () => {
  const rows: DwRow[] = [
    { _entryId: "a", name: "Stool", sketchNo: "S-1" },
    { _entryId: "b", name: "Tray" },
    { _entryId: "c", name: "Lamp" }
  ];
  const arranged = arrangeRows(rows, ["c", "a", "b"], { by: "Meera", at: "2026-08-20" });
  expect(arranged.map((row) => row._entryId)).toEqual(["c", "a", "b"]);
  expect(arranged.every((row) => row.rankFixedBy === "Meera" && row.rankFixedAt === "2026-08-20")).toBe(true);
  expect(arranged[1]).toMatchObject({ _entryId: "a", name: "Stool", sketchNo: "S-1" });

  expect(arranged.some((row) => "_ordinal" in row)).toBe(false);
});

test("a row the order cannot name is kept, not dropped", () => {
  const rows: DwRow[] = [{ _entryId: "a" }, { _clientKey: "local-1" }, { _entryId: "b" }];
  const arranged = arrangeRows(rows, ["b", "a"], null);
  expect(arranged.map((row) => row._entryId ?? row._clientKey)).toEqual(["b", "a", "local-1"]);
});
