import { expect, test } from "@playwright/test";

import {
  DW_DECISION_EDGES,
  DW_FROZEN_APPROVED,
  DW_FROZEN_HANDED_ON,
  DW_LEGAL_TRANSITIONS,
  dwFrozenReason,
  dwIsFrozen,
  dwPatchableFrom
} from "@/lib/designWorkshops";

test("a report handed on to the office takes no header edit; a legacy SUBMITTED row keeps its way back", () => {
  expect(dwPatchableFrom("SUBMITTED", { handedOn: true })).toEqual([]);
  expect(dwPatchableFrom("SUBMITTED")).toEqual(expect.arrayContaining(["IN_PROGRESS", "PRE_SUBMISSION", "ARCHIVED"]));
  expect(dwPatchableFrom("SUBMITTED")).not.toContain("NEEDS_REVISION");
  expect(DW_LEGAL_TRANSITIONS.SUBMITTED).toContain("NEEDS_REVISION");
  expect(DW_DECISION_EDGES.some(([a, b]) => a === "SUBMITTED" && b === "NEEDS_REVISION")).toBe(true);
  expect(dwPatchableFrom("APPROVED")).toEqual([]);
});

test("approved and handed-on reports are frozen, a legacy SUBMITTED row is not", () => {
  expect(dwIsFrozen({ status: "APPROVED" })).toBe(true);
  expect(dwIsFrozen({ status: "SUBMITTED", handedOnAt: "2026-10-09T10:00:00Z" })).toBe(true);
  expect(dwIsFrozen({ status: "SUBMITTED", handedOnAt: null })).toBe(false);
  expect(dwIsFrozen({ status: "PRE_SUBMISSION" })).toBe(false);
  expect(dwFrozenReason({ status: "APPROVED" })).toBe(DW_FROZEN_APPROVED);
  expect(dwFrozenReason({ status: "SUBMITTED", handedOnAt: "2026-10-09T10:00:00Z" })).toBe(DW_FROZEN_HANDED_ON);
  expect(dwFrozenReason({ status: "IN_PROGRESS" })).toBeNull();
});
