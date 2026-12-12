import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import {
  DW_DECISION_EDGES,
  DW_FROZEN_APPROVED,
  DW_FROZEN_HANDED_ON,
  DW_LEGAL_TRANSITIONS,
  dwFrozenReason,
  dwIsFrozen,
  dwPatchableFrom,
  type DwStatus
} from "@/lib/designWorkshops";
const RECORD_PAGE_SRC = readFileSync(
  join(__dirname, "..", "app", "(protected)", "design-workshops", "[id]", "page.tsx"),
  "utf8"
);

function submissionActionStatuses(): Record<string, DwStatus> {
  const out: Record<string, DwStatus> = {};
  for (const m of RECORD_PAGE_SRC.matchAll(
    /const ([A-Z_]+): SubmissionAction = \{\s*status: "([A-Z_]+)"/g
  )) {
    out[m[1]] = m[2] as DwStatus;
  }
  return out;
}

function candidateTable(): Record<string, string[]> {
  const fn = RECORD_PAGE_SRC.match(
    /function candidatesFor\(status: string\): SubmissionAction\[\] \{[\s\S]*?^\}/m
  );
  expect(fn, "candidatesFor is no longer a module-level switch in the record page").not.toBeNull();
  const table: Record<string, string[]> = {};
  let pending: string[] = [];
  for (const line of fn![0].split("\n")) {
    const caseMatch = line.match(/case "([A-Z_]+)":/);
    if (caseMatch) {
      pending.push(caseMatch[1]);
      continue;
    }
    const ret = line.match(/return \[([^\]]*)\];/);
    if (ret && pending.length > 0) {
      const names = ret[1]
        .split(",")
        .map((n) => n.trim())
        .filter(Boolean);
      for (const status of pending) table[status] = names;
      pending = [];
    }
  }
  return table;
}

test("no button the record page offers is an edge a header edit may not take", () => {
  const statuses = submissionActionStatuses();
  const table = candidateTable();
  expect(Object.keys(table).length, "no switch arms were read out of candidatesFor").toBeGreaterThan(4);

  for (const [from, names] of Object.entries(table)) {
    const patchable = dwPatchableFrom(from);
    const wanted = names.map((n) => statuses[n]).filter(Boolean);
    const refused = wanted.filter((to) => !patchable.includes(to));
    expect(
      refused,
      `from ${from} the card would draw a button writing ${refused.join(", ")}, which ` +
        `update_design_workshop answers 422 to — the graph allows only ${patchable.join(", ")}`
    ).toEqual([]);
    if (names.length > 0) {
      const offered = wanted.filter((to) => patchable.includes(to));
      expect(offered.length, `every candidate from ${from} was struck out by the graph`).toBeGreaterThan(0);
    }
  }
});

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
