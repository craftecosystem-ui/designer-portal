import { expect, test } from "@playwright/test";

import { groupRows, type SelectOption } from "@/components/ui/selectFilter";
import {
  GROUP_ON_THIS_RECORD,
  GROUP_OPEN,
  designWorkshopOptions,
  fieldWorkshopOptions,
  type DesignWorkshopRow,
  type FieldWorkshopRow,
  type WorkshopListState
} from "@/lib/workshopOptions";

test("grouping preserves each row's index into the rendered array", () => {
  const rendered: SelectOption[] = [
    { value: "", label: "Leave out" },
    { value: "p1", label: "Proposal one", group: "Proposed" },
    { value: "e1", label: "Everything one", group: "Everywhere" },
    { value: "p2", label: "Proposal two", group: "Proposed" }
  ];
  const buckets = groupRows(rendered);
  expect(buckets.map((bucket) => bucket.group)).toEqual([null, "Proposed", "Everywhere"]);
  expect(buckets.flatMap((bucket) => bucket.rows.map((row) => row.index))).toEqual([0, 1, 3, 2]);
  expect(buckets[1].rows.map((row) => row.option.value)).toEqual(["p1", "p2"]);
});

const dw = (over: Partial<DesignWorkshopRow> & { id: string }): DesignWorkshopRow => ({
  title: "",
  status: "IN_PROGRESS",
  craftName: null,
  clusterName: null,
  state: null,
  startDate: null,
  createdAt: null,
  deletedAt: null,
  ...over
});

const fw = (over: Partial<FieldWorkshopRow> & { id: string }): FieldWorkshopRow => ({ title: "", ...over });

const dwList = (
  rows: DesignWorkshopRow[],
  total: number | null = rows.length,
  truncated = false
): WorkshopListState<DesignWorkshopRow> => ({ kind: "ok", rows, total, truncated });

const fwList = (
  rows: FieldWorkshopRow[],
  total: number | null = rows.length,
  truncated = false
): WorkshopListState<FieldWorkshopRow> => ({ kind: "ok", rows, total, truncated });

const REFUSE = { mode: "refuse" } as const;

const AUG_2026 = Date.parse("2026-08-29T09:00:00Z");

test("an off-page value is recovered only where the caller said to recover it", () => {
  const stored = dw({ id: "gone", title: "Last year's workshop", startDate: "2025-02-02" });
  const page = [dw({ id: "here", title: "Ajrakh", startDate: "2026-06-06" })];

  const refused = designWorkshopOptions(dwList(page), { group: true, offPage: REFUSE });
  expect(refused.options.map((option) => option.value)).toEqual(["here"]);
  expect(refused.recovered).toBe(false);

  const recovered = designWorkshopOptions(dwList(page), {
    group: true,
    offPage: { mode: "recover", row: stored }
  });
  expect(recovered.options.map((option) => option.value)).toEqual(["gone", "here"]);
  expect(recovered.options[0].group).toBe(GROUP_ON_THIS_RECORD);
  expect(recovered.recovered).toBe(true);
  expect(recovered.drawn).toBe(1);

  const alreadyThere = designWorkshopOptions(dwList(page), {
    group: true,
    offPage: { mode: "recover", row: page[0] }
  });
  expect(alreadyThere.options.map((option) => option.value)).toEqual(["here"]);
  expect(alreadyThere.recovered).toBe(false);

  const midFlight = designWorkshopOptions(
    { kind: "loading" },
    { group: true, offPage: { mode: "recover", row: stored } }
  );
  expect(midFlight.options.map((option) => option.value)).toEqual(["gone"]);
  expect(midFlight.drawn).toBe(0);
  expect(midFlight.options[0].group).toBeUndefined();

  const notYet = designWorkshopOptions(
    { kind: "failed" },
    { group: true, offPage: { mode: "recover", row: null } }
  );
  expect(notYet.options).toEqual([]);

  const withTrash = designWorkshopOptions(
    dwList([...page, dw({ id: "binned", title: "Deleted workshop", deletedAt: "2026-08-01" })]),
    { group: true, offPage: { mode: "recover", row: dw({ id: "filed-in-trash", title: "Deleted, and this record is in it", deletedAt: "2026-08-01" }) } }
  );
  expect(withTrash.options.some((option) => option.value === "binned"), "never offered").toBe(false);
  expect(withTrash.options[0].value, "…and still reported").toBe("filed-in-trash");
  expect(withTrash.options[0].group).toBe(GROUP_ON_THIS_RECORD);
  expect(withTrash.drawn, "the binned row is not counted either").toBe(1);

  const fieldRecovered = fieldWorkshopOptions(
    fwList([fw({ id: "live", title: "Sanganer dyeing", startDate: "2026-08-02" })]),
    { group: true, offPage: { mode: "recover", row: fw({ id: "off", title: "Somebody else's workshop" }) }, now: AUG_2026 }
  );
  expect(fieldRecovered.options.map((option) => option.value)).toEqual(["off", "live"]);
  expect(groupRows(fieldRecovered.options).map((bucket) => bucket.group)).toEqual([
    GROUP_ON_THIS_RECORD,
    GROUP_OPEN
  ]);
});
