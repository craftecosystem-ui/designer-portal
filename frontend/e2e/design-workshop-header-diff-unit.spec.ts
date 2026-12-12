import { expect, test } from "@playwright/test";

import {
  changedKeys,
  EDITABLE_KEYS,
  EDITABLE_KEY_SET,
  storedText,
  type EditableKey
} from "@/components/designworkshop/headerDiff";
import type { DwSummary } from "@/lib/designWorkshops";

const STORED: DwSummary = {
  id: "dw_stored",
  title: "Bagru hand-block printing, monsoon sitting",
  templateId: "DCH_STANDARD",
  status: "IN_PROGRESS",
  workshopCode: "DPW-2026-0141",
  scheme: "Design & Technology Upgradation",
  craftName: "Hand-block printing",
  clusterName: "Bagru",
  state: "Rajasthan",
  district: "Jaipur",
  venue: "Chhipa Mohalla community hall",
  startDate: "2026-07-20",
  endDate: "2026-08-02",
  designerName: "A. Deshpande",
  implementingAgency: "NIFT Jodhpur",
  sponsor: "Office of the Development Commissioner (Handicrafts)",
  notes: "Bring the indigo vat readings from the April sitting.",
  workshopId: "wk_monsoon",
  createdById: "usr_admin",
  createdAt: "2026-07-01T09:00:00+00:00",
  updatedAt: "2026-07-19T11:20:00+00:00",
  deletedAt: null,
  dictationConsent: "NOT_RECORDED",
  dictationConsentAt: null,
  dictationConsentById: null
} as DwSummary;

function untouched(stored: DwSummary): Record<EditableKey, string> {
  return Object.fromEntries(EDITABLE_KEYS.map((key) => [key, storedText(stored[key])])) as Record<
    EditableKey,
    string
  >;
}

test("THE ONE THAT MATTERS: a form nobody typed in sends no keys at all", () => {
  expect(changedKeys(untouched(STORED), STORED)).toEqual([]);
});

test("one box typed into sends one key, and the other nine stay absent", () => {
  const onScreen = { ...untouched(STORED), clusterName: "Sanganer" };
  expect(changedKeys(onScreen, STORED)).toEqual(["clusterName"]);
});

test("EMPTYING a box that held something IS a change — clearing has to stay reachable", () => {
  expect(changedKeys({ ...untouched(STORED), notes: "" }, STORED)).toEqual(["notes"]);
  expect(changedKeys({ ...untouched(STORED), workshopId: "" }, STORED)).toEqual(["workshopId"]);
});

test("a column stored as NULL and a box left empty are the SAME fact, not a diff", () => {
  const young = { ...STORED, craftName: null, clusterName: null, state: null, district: null,
    startDate: null, endDate: null, notes: null, workshopId: null } as DwSummary;
  expect(changedKeys(untouched(young), young)).toEqual([]);
});

test("`status` is not one of the keys this form can send, and neither is any refused column", () => {
  for (const refused of [
    "status",
    "venue",
    "scheme",
    "designerName",
    "implementingAgency",
    "sponsor",
    "workshopCode",
    "designerUserId",
    "designerUserIds",
    "createdById",
    "schemaVersion",
    "dictationConsent"
  ]) {
    expect(EDITABLE_KEY_SET.has(refused)).toBe(false);
  }
  expect([...EDITABLE_KEYS]).toEqual([
    "title",
    "templateId",
    "craftName",
    "clusterName",
    "state",
    "district",
    "startDate",
    "endDate",
    "workshopId",
    "notes"
  ]);
});
