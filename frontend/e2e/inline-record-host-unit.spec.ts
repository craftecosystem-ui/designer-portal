import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { inlineSeed, refusedByUnsavedWork, scopeNoticeLines } from "@/components/designworkshop/StageReferenceField";
import { seedHasArtisan } from "@/components/forms/inlineRecordHost";
import { MEASUREMENT_GRID_PURPOSE } from "@/components/media/GridMeasurement";
import type { DwEntity, DwField, DwReferencePayload } from "@/lib/designWorkshops";

const ROOT = join(__dirname, "..");
const read = (relative: string) => readFileSync(join(ROOT, relative), "utf8").split("\r\n").join("\n");

const ARTISAN_FORM = "components/forms/ArtisanForm.tsx";
const PRODUCT_FORM = "components/forms/ProductForm.tsx";
const TOOL_FORM = "components/forms/ToolForm.tsx";
const PROCESS_FORM = "components/forms/ProcessForm.tsx";
const PICKER = "components/designworkshop/StageReferenceField.tsx";

function field(overrides: Partial<DwField> & { key: string }): DwField {
  return { label: overrides.key, type: "REF", tier: "BASIC", required: false, ...overrides } as DwField;
}

const EXISTING_PRODUCT: DwEntity = {
  key: "existingProduct",
  name: "DwExistingProduct",
  cardinality: "COLLECTION",
  title: "Existing products",
  description: "",
  parent: "",
  labelField: "name",
  fields: [
    field({ key: "artisanRef", refModel: "Artisan", refScope: "WORKSHOP" }),
    field({ key: "productRef", refModel: "ProductDocumentation", refScope: "WORKSHOP", refFilterBy: "artisanRef" }),
    field({ key: "artisanName", type: "TEXT" })
  ]
};

const PROTOTYPE: DwEntity = {
  key: "prototype",
  name: "DwPrototype",
  cardinality: "COLLECTION",
  title: "Prototypes",
  description: "",
  parent: "",
  labelField: "name",
  fields: [
    field({ key: "artisanRef", refModel: "DwParticipant", refScope: "ALL" }),
    field({ key: "productRef", refModel: "ProductDocumentation", refScope: "WORKSHOP", refFilterBy: "artisanRef" }),
    field({ key: "productName", type: "TEXT" })
  ]
};

const productRefOf = (entity: DwEntity) => entity.fields.find((f) => f.key === "productRef") as DwField;

test("a product created from stage 6's cascade is seeded with the artisan the row names", () => {
  const seed = inlineSeed({
    entity: EXISTING_PRODUCT,
    field: productRefOf(EXISTING_PRODUCT),
    row: { artisanRef: "artisan_kamla", artisanName: "Kamla Devi" },
    filterValue: "artisan_kamla",
    linkedWorkshopId: null
  });
  expect(seed.artisanId).toBe("artisan_kamla");
  expect(seed.artisanName).toBe("Kamla Devi");
});

test("a product created from stage 13's roster cascade is NOT seeded with the participant id", () => {
  const seed = inlineSeed({
    entity: PROTOTYPE,
    field: productRefOf(PROTOTYPE),
    row: { artisanRef: "dwentry_participant_7" },
    filterValue: "dwentry_participant_7",
    linkedWorkshopId: null
  });
  expect(seed.artisanId).toBeUndefined();
  expect(seed.artisanName).toBeUndefined();
});

test("an uncascaded picker seeds no artisan at all", () => {
  const seed = inlineSeed({ field: field({ key: "artisanRef", refModel: "Artisan" }), linkedWorkshopId: "ws_1" });
  expect(seed.artisanId).toBeUndefined();
  expect(seed.workshopId).toBe("ws_1");
});

test("nothing is guessed when the design workshop has no linked workshop", () => {
  const seed = inlineSeed({
    entity: EXISTING_PRODUCT,
    field: productRefOf(EXISTING_PRODUCT),
    row: { artisanRef: "artisan_kamla", artisanName: "Kamla Devi" },
    filterValue: "artisan_kamla",
    linkedWorkshopId: null
  });
  expect(seed.workshopId).toBeUndefined();
  expect(Object.keys(seed).sort()).toEqual(["artisanId", "artisanName"]);
});

test("a cascade with nothing chosen above it seeds no artisan", () => {
  const seed = inlineSeed({
    entity: EXISTING_PRODUCT,
    field: productRefOf(EXISTING_PRODUCT),
    row: {},
    filterValue: "",
    linkedWorkshopId: "ws_1"
  });
  expect(seed.artisanId).toBeUndefined();
});

test("seedHasArtisan is what decides whether the carry banner may still claim the artisan", () => {
  expect(seedHasArtisan(undefined)).toBe(false);
  expect(seedHasArtisan({ workshopId: "ws_1" })).toBe(false);
  expect(seedHasArtisan({ artisanId: "a1" })).toBe(true);
  expect(seedHasArtisan({ artisanName: "Kamla Devi" })).toBe(true);
});

function payload(overrides: Partial<DwReferencePayload> = {}): DwReferencePayload {
  return {
    model: "ProductDocumentation",
    scope: "WORKSHOP",
    scopedToWorkshop: true,
    filtered: false,
    truncated: false,
    options: [{ id: "p1", label: "Sambalpuri saree", sublabel: "" }],
    ...overrides
  } as DwReferencePayload;
}

const WORKSHOP_SCOPED = field({ key: "productRef", refModel: "ProductDocumentation", refScope: "WORKSHOP" });

test("a LINKED workshop with nothing under it says the list is narrowed, not that the repository is empty", () => {
  const lines = scopeNoticeLines(WORKSHOP_SCOPED, payload({ options: [] }));
  expect(lines.length).toBe(1);
  expect(lines[0]).toContain("linked workshop yet");
  expect(lines[0]).toContain("Create one here");
});

test("a list that came back with records says nothing at all", () => {
  expect(scopeNoticeLines(WORKSHOP_SCOPED, payload())).toEqual([]);
});

test("the cascade's own empty list is left to the cascade to explain", () => {
  expect(scopeNoticeLines(WORKSHOP_SCOPED, payload({ options: [], filtered: true }))).toEqual([]);
});

test("an UNLINKED workshop still gets the sentence it always got, and only that one", () => {
  const lines = scopeNoticeLines(WORKSHOP_SCOPED, payload({ scopedToWorkshop: false, options: [] }));
  expect(lines.length).toBe(1);
  expect(lines[0]).toContain("Not linked to a workshop yet");
});

test("an ALL-scoped picker is never told anything about workshops", () => {
  const all = field({ key: "artisanRef", refModel: "DwParticipant", refScope: "ALL" });
  expect(scopeNoticeLines(all, payload({ scope: "ALL", options: [] }))).toEqual([]);
});

test("the truncation sentence still comes through, and can share the line", () => {
  const lines = scopeNoticeLines(WORKSHOP_SCOPED, payload({ scopedToWorkshop: false, truncated: true }));
  expect(lines.length).toBe(2);
  expect(lines[1]).toContain("First 50 matches");
});

for (const [name, path] of [
  ["ArtisanForm", ARTISAN_FORM],
  ["ProductForm", PRODUCT_FORM],
  ["ToolForm", TOOL_FORM]
] as const) {
  test(`${name}'s Cancel asks the host to leave rather than popping history`, () => {
    const source = read(path);
    expect(source).toContain("function leave() {\n    if (onCancel) onCancel();\n    else router.back();\n  }");
    expect(source).toContain("onClick={handleBack}");
  });

  test(`${name} tells its own Cancel apart from the page's back arrow before "Discard" answers`, () => {
    const source = read(path);
    expect(source).toContain("    if (dirty) {\n      setPromptFromCancel(true);\n      setBackPromptOpen(true);\n    } else leave();");
    expect(source).toContain("useLeaveGuard(dirty, () => setBackPromptOpen(true));");
    expect(source.match(/setPromptFromCancel\(false\);/g)?.length, "keep editing, discard, save").toBe(3);
  });

  test(`${name}'s "Discard" completes the exit that asked, and neither one navigates`, () => {
    const source = read(path);
    const discard = source.slice(source.indexOf("onDiscard={() => {"), source.indexOf("onSave={() => {"));
    expect(discard, "the form's own Cancel: empty the form, stay put").toContain("if (promptFromCancel) leave();");
    expect(discard, "the host's back arrow: finish what it started").toContain("else leaveAfterDiscard();");
    expect(discard).not.toContain("router.back();");
    expect(source.match(/router\.back\(\);/g)?.length).toBe(1);
  });

  test(`${name} falls back to the ordinary exit when no host supplies the new one`, () => {
    const source = read(path);
    expect(source).toContain(
      "function leaveAfterDiscard() {\n    if (onDiscardAndLeave) onDiscardAndLeave();\n    else leave();\n  }"
    );
  });
}

test("the second exit is ONE contract member, declared once and consumed by all four forms", () => {
  const contract = read("components/forms/inlineRecordHost.ts");
  expect(contract).toContain("onDiscardAndLeave?: () => void;");
  expect(contract).toContain(
    'export type InlineRecordSurfaceProps = Pick<InlineRecordHostProps<unknown>, "footerFields" | "onDiscardAndLeave">;'
  );

  const process = read(PROCESS_FORM);
  expect(process).toContain(
    "function leaveAfterDiscard() {\n    if (onDiscardAndLeave) onDiscardAndLeave();\n    else onCancel();\n  }"
  );
  expect(process).toContain("if (promptFromCancel) onCancel();");
  expect(process).toContain("else leaveAfterDiscard();");
  expect(process).toContain("useLeaveGuard(dirty, () => setGuardOpen(true));");
  expect(process.match(/setPromptFromCancel\(false\);/g)?.length, "keep editing, discard and save").toBe(3);

  for (const path of [ARTISAN_FORM, PRODUCT_FORM, TOOL_FORM, PROCESS_FORM]) {
    const source = read(path);
    expect(source, `${path} must destructure the shared callback`).toContain("\n  onDiscardAndLeave,\n");
    expect(source, `${path} must not re-declare it`).not.toContain("onDiscardAndLeave?: () => void;");
    expect(source, `${path} must intersect the shared surface type`).toContain("} & InlineRecordSurfaceProps)");
  }
});

test("the refused exit is carried, and every control that is refused hands one over", () => {
  const guard = read("components/UnsavedChangesGuard.tsx");

  expect(guard, "LeaveInterceptor must carry the pending act").not.toContain(
    "export type LeaveInterceptor = () => boolean;"
  );
  expect(guard).toContain("export type LeaveInterceptor = (pending: PendingLeave) => boolean;");
  expect(guard).toContain("intercept: (pending: PendingLeave) => boolean;");
  expect(guard, "the hook a control calls takes the act too").toContain(
    "export function useLeaveInterceptor(): (pending: PendingLeave) => boolean {"
  );

  expect(guard).toContain("const held = useRef<{ act: PendingLeave; blockedBy: LeaveInterceptor } | null>(null);");
  expect(guard, "an answer from anyone but the blocker is ignored").toContain(
    "if (!pending || pending.blockedBy !== answeredBy) return;"
  );
  expect(guard, "an exit held for a form that no longer exists can never be answered").toContain(
    "if (held.current?.blockedBy === next) held.current = null;"
  );
  expect(guard).toContain("if (entry === skip) continue;");
  expect(guard).toContain("if (!ask(pending.act, answeredBy)) pending.act();");

  const back = read("components/BackButton.tsx");
  expect(back, "the arrow's two destinations are one act, chosen where they are known").toContain(
    "const go = href ? () => router.push(href) : () => router.back();"
  );
  expect(back).toContain("if (interceptLeave(go)) return;");

  const stage = read("app/(protected)/design-workshops/[id]/stages/[stageKey]/page.tsx");
  expect(stage).toContain("if (interceptLeave(() => void go())) return;");
  expect(stage, "the banked act performs the navigation whatever the flush did").toMatch(
    /const go = async \(\) => \{\s*try \{\s*await flushLocal\(\);\s*\} catch \{[\s\S]*?\}\s*action\(\);\s*\};/
  );

  const entity = read("components/designworkshop/EntityForm.tsx");
  expect(entity).toContain("const open = () => setOpenKey((current) => (current === rowKey ? null : rowKey));");
  expect(entity).toContain("if (closing !== null && interceptLeave(open)) return;");

  const picker = read("components/designworkshop/StageReferenceField.tsx");
  expect(picker, "the picker consults the same guard as the back arrow").toContain(
    'import { useLeaveInterceptor } from "@/components/UnsavedChangesGuard";'
  );
  expect(picker, "a pick is asked about only when the pointer would really move").toContain(
    "if (option.id !== selectedId && interceptLeave(() => commitChoice(option))) {"
  );
  expect(picker, "clearing the link remounts the form too").toContain("if (interceptLeave(unlink)) {");
  expect(picker).toContain("if (decision.commit && !chooseNow(decision.commit)) {");
  for (const retry of ["choose the record again", "scan the card again", "press “Clear the link” again"]) {
    expect(picker, `the ${retry} refusal is worded by the shared helper`).toContain(
      `refusedByUnsavedWork("${retry}")`
    );
    const line = refusedByUnsavedWork(retry);
    expect(line.tone, "a refusal is not a confirmation").toBe("warn");
    expect(line.text).toBe(
      `Unsaved work on this stage. Answer the prompt, then ${retry}.`
    );
  }
  expect(picker, "no notice may promise an exit no form performs yet").not.toContain(
    "the scanned record is chosen"
  );
  expect(picker, "the picker cannot know which form raised the prompt").not.toContain(
    "the record form below this picker has unsaved work"
  );
});

test.fixme("the record forms answer the prompt with the act the guard is holding", () => {
  const guard = read("components/UnsavedChangesGuard.tsx");
  const embed = read("components/designworkshop/StageRecordEmbed.tsx");
  expect(guard).toContain("return { completeLeave, abandonLeave };");
  for (const path of [ARTISAN_FORM, PRODUCT_FORM, TOOL_FORM, PROCESS_FORM]) {
    const source = read(path);
    expect(source, `${path} must finish the exit in the branch that means "leave"`).toMatch(
      /else \{\s*(completeLeave\(\);\s*leaveAfterDiscard\(\);|leaveAfterDiscard\(\);\s*completeLeave\(\);)\s*\}/
    );
    const discard = source.slice(source.indexOf("onDiscard={() => {"));
    const beforeTheBranch = discard.slice(0, discard.indexOf("if (promptFromCancel)"));
    expect(beforeTheBranch, `${path} must not complete the exit on its own Cancel`).not.toContain("completeLeave()");
    const keepEditing = source.slice(source.indexOf("onKeepEditing={() => {"));
    expect(keepEditing.slice(0, keepEditing.indexOf("}}")), `${path} must forget the act on "Keep editing"`).toContain(
      "abandonLeave()"
    );
  }
  expect(embed).not.toContain("press the same control again");
  expect(read(PICKER), "the picker no longer tells a designer to press its control again").not.toContain(
    "Answer the prompt on screen, then"
  );
});

test("the contract no longer describes a handoff none of the four forms implements", () => {
  const contract = read("components/forms/inlineRecordHost.ts");
  expect(contract).not.toContain("call this from a button beside it, once the message has been read");

  for (const [path, callback] of [
    [ARTISAN_FORM, "if (onCreated) onCreated(saved);"],
    [PRODUCT_FORM, "if (onCreated) onCreated(saved);"],
    [TOOL_FORM, "if (onCreated) onCreated(saved);"]
  ] as const) {
    expect(read(path), `${path} reports the record from the partial-failure branch`).toContain(callback);
  }
});

for (const [name, path] of [
  ["ArtisanForm", ARTISAN_FORM],
  ["ProductForm", PRODUCT_FORM],
  ["ToolForm", TOOL_FORM],
  ["ProcessForm", PROCESS_FORM]
] as const) {
  test(`${name} reports a queued save to its host instead of returning silently`, () => {
    const source = read(path);
    expect(source).toContain("onQueued");
    const queued = source.slice(source.indexOf("outcome.queued"));
    expect(queued.slice(0, 2000)).toMatch(/if \(onQueued\)/);
  });
}

test("the grid marker is the exact string the server and the handset agree on", () => {
  expect(MEASUREMENT_GRID_PURPOSE).toBe("MEASUREMENT_GRID");
});

for (const [name, path] of [
  ["ProductForm", PRODUCT_FORM],
  ["ToolForm", TOOL_FORM]
] as const) {
  test(`${name} marks its grid photographs on both the online and the queued path, and marks nothing else`, () => {
    const source = read(path);
    const marker = /extraMetadata: \{ purpose: MEASUREMENT_GRID_PURPOSE \}/;

    const queuedGrid = source.slice(
      source.indexOf("...(Object.entries(gridFiles) as [GridGroup, File][]).map("),
      source.indexOf("files: mediaFiles,")
    );
    expect(queuedGrid, "the queued grid entry carries the marker").toMatch(marker);

    const onlineGrid = source.slice(
      source.indexOf("for (const [group, file] of Object.entries(gridFiles)"),
      source.indexOf("if (mediaFiles.length) {")
    );
    expect(onlineGrid, "the online grid upload carries the marker").toMatch(marker);

    const elsewhere = source.split(queuedGrid).join("").split(onlineGrid).join("");
    expect(elsewhere, "no other upload on this form is marked as a measurement grid").not.toMatch(marker);
  });
}

test("the unsaved-changes guard holds a stack, and a form only ever disarms itself", () => {
  const guard = read("components/UnsavedChangesGuard.tsx");
  expect(guard).toContain("register: (interceptor: LeaveInterceptor) => () => void;");
  expect(guard).toContain("const interceptors = useRef<LeaveInterceptor[]>([]);");
  expect(guard).toContain("for (let index = stack.length - 1; index >= 0; index -= 1) {");
  expect(guard, "the walk records the blocker and stops at it").toMatch(
    /if \(entry\(pending\)\) \{\s*held\.current = \{ act: pending, blockedBy: entry \};\s*return true;\s*\}/
  );
  expect(guard).not.toContain("const top = interceptors.current[interceptors.current.length - 1];");
  expect(guard).toContain("interceptors.current.filter((entry) => entry !== next)");
  expect(guard).toContain("unregister();");
  expect(guard).not.toContain("interceptors.current = [];");
  expect(guard).not.toContain("only one form is ever on screen at a time so a single slot is enough");
});
