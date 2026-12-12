import { expect, test } from "@playwright/test";

import type { DwEntity, DwField, DwStage } from "@/lib/designWorkshops";
import { prefillPatch } from "@/lib/designerPrefill";

const field = (key: string, extra: Partial<DwField> = {}) => ({ key, label: key, type: "TEXT", ...extra }) as DwField;
const entity = (key: string, cardinality: DwEntity["cardinality"], keys: string[]) =>
  ({ key, name: key, cardinality, title: key, description: "", parent: "", labelField: "", fields: keys.map((k) => field(k)) }) as DwEntity;
const stage = (...entities: DwEntity[]) => ({ entities }) as Pick<DwStage, "entities">;

const SETUP = stage(entity("workshopSetup", "SINGLETON", ["designerName", "designerInstitution", "craftName"]));
const PLAN = stage(
  entity("workshopPlan", "SINGLETON", [
    "designerProfile",
    "designerExperience",
    "designerQualification",
    "designerPhone",
    "designerEmail",
    "designerAddress",
    "designerCity",
    "designerState",
    "designerPincode",
    "designerEmpanelmentDate",
    "designerPhoto"
  ]),
  entity("participant", "COLLECTION", ["designerName"])
);

const PROFILE = {
  designerName: "Latha Nayak",
  designerInstitution: "NIFT Bhubaneswar",
  designerProfile: "Fourteen years on ikat.",
  designerExperience: 14,
  designerQualification: "M.Des",
  designerPhone: "+91 9876500001",
  designerEmail: "latha@nift.ac.in",
  designerAddress: "Plot 3, Chandaka",
  designerCity: "Bhubaneswar",
  designerState: "Odisha",
  designerPincode: "751024",
  designerEmpanelmentDate: "2026-03-14",
  designerPhoto: "cm-photo"
};

test("a typed box is never overwritten; blank ones still fill", () => {
  const patch = prefillPatch(SETUP, { designerName: "R. Mohanty", designerInstitution: "  " }, PROFILE);
  expect(patch).toEqual({ designerInstitution: "NIFT Bhubaneswar" });
  expect(prefillPatch(PLAN, { designerExperience: 0 }, PROFILE).designerExperience).toBeUndefined();
});
