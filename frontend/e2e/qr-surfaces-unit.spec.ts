import { expect, test } from "@playwright/test";

import {
  scanCommitDecision,
  scanLookupOutcome,
  type ScanHeld
} from "@/components/designworkshop/StageReferenceField";
import type { DwField, DwReferenceOption, DwReferencePayload } from "@/lib/designWorkshops";
import { type WorkshopCodeRef } from "@/lib/workshopCodes";

function refField(overrides: Partial<DwField> & { key: string; label: string }): DwField {
  return { type: "REF", tier: "BASIC", required: false, ...overrides } as DwField;
}

const PRODUCT_BOX = refField({
  key: "productRef",
  label: "Product",
  refModel: "ProductDocumentation",
  refScope: "WORKSHOP",
  refFilterBy: "artisanRef"
});

const ARTISAN_BOX = refField({ key: "artisanRef", label: "Artisan", refModel: "Artisan", refScope: "WORKSHOP" });

function answer(overrides: Partial<DwReferencePayload>): DwReferencePayload {
  return {
    model: "ProductDocumentation",
    scope: "WORKSHOP",
    scopedToWorkshop: true,
    filtered: false,
    truncated: false,
    outOfScope: false,
    options: [],
    ...overrides
  };
}

const option = (id: string, label: string): DwReferenceOption => ({ id, label, sublabel: "", data: { name: label } });

const ARTISAN_CODE: WorkshopCodeRef = { recordType: "artisan", id: "cmsik2jg8000eh8xc1lcy661a" };
const PRODUCT_CODE: WorkshopCodeRef = { recordType: "product", id: "cmsik2jg8000eh8xc1lcy662b" };

test("an out-of-scope record is SAID and never returned as a choice", () => {
  const outcome = scanLookupOutcome({
    field: PRODUCT_BOX,
    ref: PRODUCT_CODE,
    payload: answer({ outOfScope: true, outOfScopeOption: option(PRODUCT_CODE.id, "Blue block-printed bag") }),
    cascadeLabel: "Artisan"
  });

  expect(outcome.ok).toBe(false);
  if (outcome.ok) return;
  expect(outcome.message).toContain("Blue block-printed bag");
  expect(outcome.message).toContain("different workshop");
  expect(outcome.message).toContain("Link that record to this workshop");
  expect(outcome.message).toContain("Nothing on this row has been changed");
});

test("a code that resolves to nothing gets one sentence that cannot be read as an existence check", () => {
  const missing = scanLookupOutcome({
    field: ARTISAN_BOX,
    ref: ARTISAN_CODE,
    payload: answer({ model: "Artisan", options: [] }),
    cascadeLabel: ""
  });
  expect(missing.ok).toBe(false);
  if (missing.ok) return;

  expect(missing.message).toContain("may not be in the records");
  expect(missing.message).toContain("don't have access to");
  expect(missing.message).toContain("artisan");

  const cascaded = scanLookupOutcome({
    field: PRODUCT_BOX,
    ref: PRODUCT_CODE,
    payload: answer({ options: [] }),
    cascadeLabel: "Artisan"
  });
  expect(cascaded.ok).toBe(false);
  if (cascaded.ok) return;
  expect(cascaded.message).toContain("chosen on this row");
});

test("a resolved record is handed back as the row to choose, and only when the id agrees", () => {
  const hit = scanLookupOutcome({
    field: PRODUCT_BOX,
    ref: PRODUCT_CODE,
    payload: answer({ options: [option(PRODUCT_CODE.id, "Blue block-printed bag")] }),
    cascadeLabel: "Artisan"
  });
  expect(hit.ok).toBe(true);
  if (!hit.ok) return;
  expect(hit.option.id).toBe(PRODUCT_CODE.id);

  const wrongRow = scanLookupOutcome({
    field: PRODUCT_BOX,
    ref: PRODUCT_CODE,
    payload: answer({ options: [option("cmsik2jg8000eh8xc1lcy999z", "Another artisan's bag")] }),
    cascadeLabel: "Artisan"
  });
  expect(wrongRow.ok).toBe(false);

  const prototypeBox = refField({ key: "prototypeRef", label: "Prototype", refModel: "DwPrototype" });
  const byClientKey: WorkshopCodeRef = { recordType: "prototype", id: "b7b1f6e0-0a54-4f0e-9d5f-2c1f3a4b5c6d" };
  const local = scanLookupOutcome({
    field: prototypeBox,
    ref: byClientKey,
    payload: answer({ model: "DwPrototype", options: [option("cmsik2jg8000eh8xc1lcy663c", "Bag, second try")] }),
    cascadeLabel: ""
  });
  expect(local.ok).toBe(true);

  const unnarrowed = scanLookupOutcome({
    field: prototypeBox,
    ref: byClientKey,
    payload: answer({
      model: "DwPrototype",
      truncated: true,
      options: [option("cmsik2jg8000eh8xc1lcy663c", "Bag, second try")]
    }),
    cascadeLabel: ""
  });
  expect(unnarrowed.ok).toBe(false);
});

const HELD = (filter: string, id = PRODUCT_CODE.id): ScanHeld => ({
  id,
  filter,
  option: option(id, "Blue block-printed bag")
});

const FOUND = { ok: true, label: "Blue block-printed bag" } as const;

test("a scan answered after the row's artisan changed is refused, and nothing is written", () => {
  const stale = scanCommitDecision({
    held: HELD("artisan-kamla"),
    ref: PRODUCT_CODE,
    resolution: FOUND,
    filterValue: "artisan-rekha",
    field: PRODUCT_BOX
  });
  expect(stale.commit).toBeNull();
  expect(stale.notice).toContain("changed while that code was being looked up");
  expect(stale.notice).toContain("Nothing on this row has been changed");

  const fresh = scanCommitDecision({
    held: HELD("artisan-kamla"),
    ref: PRODUCT_CODE,
    resolution: FOUND,
    filterValue: "artisan-kamla",
    field: PRODUCT_BOX
  });
  expect(fresh.commit?.id).toBe(PRODUCT_CODE.id);

  const uncascaded = scanCommitDecision({
    held: { ...HELD("", ARTISAN_CODE.id), option: option(ARTISAN_CODE.id, "Kamla Devi") },
    ref: ARTISAN_CODE,
    resolution: { ok: true, label: "Kamla Devi" },
    filterValue: "",
    field: ARTISAN_BOX
  });
  expect(uncascaded.commit?.id).toBe(ARTISAN_CODE.id);
});
