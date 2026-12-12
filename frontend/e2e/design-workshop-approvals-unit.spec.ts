import { expect, test } from "@playwright/test";

import {
  approvalActions,
  NO_DECISION_REASON,
  noDecisionSentence,
  pinnableExport,
  REVISE_COPY,
  type DwApprovalDetail
} from "@/lib/designWorkshopApprovals";
import { APPROVAL_AUTHORITY_REFUSAL, canAccessRoute, ROUTE_GUARDS, ROLES_BY_RANK } from "@/lib/permissions";
import type { User, UserRole } from "@/lib/types";

const user = (role: UserRole): User => ({ id: `u-${role}`, email: "a@b.c", name: role, role }) as User;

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

test("an approved report offers Hand on and Withdraw the approval", () => {
  const actions = approvalActions(
    detail({ status: "APPROVED", mayDecide: { approve: false, revise: true, handOn: true }, refusals: {} })
  );
  expect(actions.map((a) => a.verb)).toEqual(["handOn", "revise"]);
  expect(actions[1].label).toBe(REVISE_COPY.WITHDRAW.button);
  expect(actions[0].primary).toBe(true);
});

test("a handed-on report offers only the return from the office; a legacy SUBMITTED row offers nothing", () => {
  const handedOn = detail({ status: "SUBMITTED", handedOnAt: "2026-10-09T11:00:00Z", mayDecide: { revise: true }, reviseKind: "RETURN_FROM_OFFICE" });
  expect(approvalActions(handedOn).map((a) => a.label)).toEqual([REVISE_COPY.RETURN_FROM_OFFICE.button]);
  const legacy = detail({ status: "SUBMITTED", handedOnAt: null, reviseKind: null, mayDecide: {} });
  expect(approvalActions(legacy)).toEqual([]);
  expect(noDecisionSentence(legacy)).toMatch(/before reports were approved/);
});

test("statuses with nothing to decide offer nothing and say why", () => {
  for (const status of ["NEEDS_REVISION", "DRAFT", "IN_PROGRESS", "COMPLETE", "ARCHIVED", "SOMETHING_NEW"]) {
    const d = detail({ status, reviseKind: null });
    expect(approvalActions(d), status).toEqual([]);
    expect(noDecisionSentence(d), status).toBeTruthy();
  }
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

test("an absent mayDecide is a refusal with a sentence, never a live button", () => {
  const actions = approvalActions(detail({ mayDecide: undefined, refusals: undefined }));
  expect(actions.every((a) => !a.allowed)).toBe(true);
  expect(actions.every((a) => a.reason === NO_DECISION_REASON)).toBe(true);
});

test("a deleted report offers nothing", () => {
  expect(approvalActions(detail({ deletedAt: "2026-10-09T00:00:00Z" }))).toEqual([]);
});

test("only an export made after the approval can be named as the file that went", () => {
  const latest = { id: "e1", format: "DOCX", generatedAt: "2026-10-09T12:00:00Z" };
  expect(pinnableExport({ latestExport: latest, approvedAt: "2026-10-09T10:00:00Z" })?.id).toBe("e1");
  expect(pinnableExport({ latestExport: latest, approvedAt: "2026-10-09T13:00:00Z" })).toBeNull();
  expect(pinnableExport({ latestExport: null, approvedAt: "2026-10-09T10:00:00Z" })).toBeNull();
});

test("the screen opens for the Ministry Admin and the master admin only, with the server's refusal", () => {
  const guard = ROUTE_GUARDS.find((row) => row.path === "/design-workshop-approvals");
  expect(guard?.message).toBe(APPROVAL_AUTHORITY_REFUSAL);
  expect(guard?.ministry).toBe(true);
  const open = ROLES_BY_RANK.filter((role) => canAccessRoute(user(role), "/design-workshop-approvals/dw_1"));
  expect([...open].sort()).toEqual(["MASTER_ADMIN", "MINISTRY_ADMIN"]);
});
