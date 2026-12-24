import { expect, test } from "@playwright/test";

import { approvalActions, pinnableExport, REVISE_COPY, type DwApprovalDetail } from "@/lib/designWorkshopApprovals";

function detail(overrides: Partial<DwApprovalDetail>): DwApprovalDetail {
  return {
    id: "dw_1",
    title: "Bagru block printing",
    status: "PRE_SUBMISSION",
    submissionRound: 2,
    updatedAt: "2026-10-09T10:00:00Z",
    deletedAt: null,
    stages: {},
    completeness: {},
    schemaVersion: "v1",
    mayDecide: { approve: true, revise: true, handOn: false },
    decisionRefusal: null,
    refusals: { approve: null, revise: null, handOn: "Only an approved report can be handed on to the office." },
    ...overrides
  } as DwApprovalDetail;
}

test("Pre-submission offers Approve and Send back, both live when the server says yes", () => {
  const actions = approvalActions(detail({}));
  expect(actions.map((a) => a.verb)).toEqual(["approve", "revise"]);
  expect(actions.map((a) => a.label)).toEqual(["Approve", REVISE_COPY.RETURN.button]);
  expect(actions.every((a) => a.allowed && a.reason === null)).toBe(true);
});

test("the rule-7 refusal switches every decision off and is the sentence each one shows", () => {
  const refusal = "You inspect this workshop, so you cannot decide on its report: the officer who inspects a report is not the one who signs it off.";
  const actions = approvalActions(detail({ decisionRefusal: refusal, mayDecide: { approve: false, revise: false } }));
  expect(actions.length).toBe(2);
  for (const action of actions) {
    expect(action.allowed).toBe(false);
    expect(action.reason).toBe(refusal);
  }
});

test("only an export made after the approval can be named as the file that went", () => {
  const latest = { id: "e1", format: "DOCX", generatedAt: "2026-10-09T12:00:00Z" };
  expect(pinnableExport({ latestExport: latest, approvedAt: "2026-10-09T10:00:00Z" })?.id).toBe("e1");
  expect(pinnableExport({ latestExport: latest, approvedAt: "2026-10-09T13:00:00Z" })).toBeNull();
  expect(pinnableExport({ latestExport: null, approvedAt: "2026-10-09T10:00:00Z" })).toBeNull();
});
