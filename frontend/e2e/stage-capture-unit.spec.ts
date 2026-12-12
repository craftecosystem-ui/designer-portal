import { expect, test } from "@playwright/test";

import { applyAutoNumbers } from "@/lib/autoNumber";
import { type DwEntity, type DwField, type DwRow } from "@/lib/designWorkshops";
import { fillValues, stillApplies, suggestedRows, type DwAssistSuggestion } from "@/lib/stageAssist";
import { attendedDays, isLegacyAttendance, rosterValues } from "@/lib/stageComputed";

const field = (over: Partial<DwField>): DwField =>
  ({ key: "k", label: "K", type: "TEXT", tier: "BASIC", required: false, ...over }) as DwField;

const sketchNo = field({ key: "sketchNo", autoNumber: "S" });

test.describe("C6 numbering", () => {

  test("only new rows are numbered, in order, and existing numbers are never touched", () => {
    const entity = { key: "sketch", fields: [sketchNo] } as unknown as DwEntity;
    const old: DwRow[] = [{ _clientKey: "a", sketchNo: "S-01" }, { _clientKey: "b", sketchNo: "" }];
    const next = applyAutoNumbers(entity, old, [...old, { _clientKey: "c" }, { _clientKey: "d" }]);
    expect(next.map((r) => r.sketchNo)).toEqual(["S-01", "", "S-03", "S-04"]);
  });
});

test.describe("C7 attendance and C8 counts", () => {

  test("a typed legacy days-attended stands until the row is ticked", () => {
    const legacy: DwRow = { name: "Asha", attendedDays: 3 };
    expect(isLegacyAttendance(legacy)).toBe(true);
    expect(attendedDays(legacy, [1, 2, 3, 4, 5])).toBeNull();
    expect(rosterValues([legacy, { name: "Ravi" }], [1, 2, 3]).ROSTER_COMPLETED).toBeNull();
    expect(attendedDays({ ...legacy, absentDays: [] }, [1, 2, 3, 4, 5])).toBe(5);
    expect(isLegacyAttendance({ name: "Ravi", attendedDays: "" })).toBe(false);
  });
});

test.describe("suggestions", () => {
  const fill: DwAssistSuggestion = {
    id: "reportSettings:template",
    kind: "FILL",
    entityKey: "reportSettings",
    rowKey: null,
    title: "Use the workshop's template",
    detail: "",
    values: { templateId: "PHOTO_CATALOGUE" }
  };

  test("a FILL lands only on blank boxes and goes away once filled", () => {
    expect(fillValues(fill, {})).toEqual({ templateId: "PHOTO_CATALOGUE" });
    expect(fillValues(fill, { templateId: "DCH_STANDARD" })).toEqual({});
    expect(stillApplies(fill, {}, {})).toBe(true);
    expect(stillApplies(fill, { templateId: "DCH_STANDARD" }, {})).toBe(false);
  });

  test("ADD_ROWS rows each get their own client key", () => {
    const rows = suggestedRows({ ...fill, kind: "ADD_ROWS", rows: [{ dayNumber: 2 }, { dayNumber: 3 }] });
    expect(rows).toHaveLength(2);
    expect(rows[0]._clientKey).not.toBe(rows[1]._clientKey);
    expect(rows[1].dayNumber).toBe(3);
  });
});
