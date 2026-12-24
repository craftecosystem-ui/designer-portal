import { expect, test } from "@playwright/test";
import {
  inspectableListQuery
} from "@/lib/designWorkshopInspections";

test.describe("F13 — the inspection list's filters", () => {
  test("blank filters are left out and set ones are sent", () => {
    expect(inspectableListQuery({ page: 1, pageSize: 20, search: "  ", statusFilter: "" })).toBe("?page=1&pageSize=20");
    expect(
      inspectableListQuery({
        statusFilter: "PRE_SUBMISSION",
        round: 0,
        state: "Odisha",
        workshopKind: "DESIGN_PROTOTYPE_DEVELOPMENT",
        dateFrom: "2026-03-01",
        dateTo: "2026-03-31"
      })
    ).toBe(
      "?statusFilter=PRE_SUBMISSION&round=0&state=Odisha&workshopKind=DESIGN_PROTOTYPE_DEVELOPMENT&dateFrom=2026-03-01&dateTo=2026-03-31"
    );
    expect(inspectableListQuery({ round: -1 })).toBe("");
    expect(inspectableListQuery({ round: 1.5 })).toBe("");
  });
});
