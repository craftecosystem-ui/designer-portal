import { gzipSync } from "node:zlib";

import { expect, test, type Locator, type Page } from "@playwright/test";

import { ME, OTHER, QuestionnaireFake } from "./support/qv2Fake";
import { TranscriptFake } from "./support/transcriptFake";

async function open(page: Page, fake: QuestionnaireFake, path: string) {
  await fake.install(page);
  await page.goto(path);
}

async function openSection(page: Page, code: string) {
  await page.locator(`[data-section='${code}'] > button[aria-expanded]`).click();
  await expect(page.locator(`[data-section-body='${code}']`)).toBeVisible();
}

async function sessionMenu(page: Page, item: string) {
  await page.getByRole("button", { name: "Session options" }).click();
  await page.locator("[data-session-actions]").getByRole("menuitem", { name: item, exact: true }).click();
}

async function typeAnswer(page: Page, code: string) {
  await page.getByRole("button", { name: `More for ${code}` }).click();
  await page.getByRole("menuitem", { name: "Type an answer" }).click();
}

test.describe.configure({ mode: "serial" });

async function tapIgnoredWhileSettling(page: Page, sheet: Locator, question: Locator) {
  await expect(sheet.locator("[data-settling]").first()).toBeAttached();
  const box = await question.boundingBox();
  expect(box).not.toBeNull();
  await page.mouse.click(box!.x + box!.width / 2, box!.y + box!.height / 2);
  await expect(question).toHaveAttribute("aria-pressed", "false");
}

test("@qf:B28 @qf:A14 @qf:Q7 the sessions list names artisans and guests, counts by status, and a content admin restores a deleted session", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire");
  const list = page.locator("[data-sessions-list]");
  await expect(list.locator("[data-session-row='s-1']")).toContainText("Giriraj Prasad Chhipa and Shopper at Johari Bazaar");
  await expect(page.locator("[data-session-status='ALL']")).toHaveText("All 2");
  await expect(page.locator("[data-session-status='OPEN']")).toHaveText("Open 2");
  await expect(page.locator("[data-session-status='FINISHED']")).toHaveText("Finished 0");
  await page.locator("[data-session-status='FINISHED']").click();
  await expect(list).toHaveCount(0);
  await page.locator("[data-session-status='ALL']").click();
  await expect(list.locator("[data-session-row]")).toHaveCount(2);
  await page.locator("[data-sessions-more]").click();
  await page.locator("[data-deleted-toggle]").click();
  await expect(list.locator("[data-session-row='s-gone']")).toBeVisible();
  await page.locator("[data-restore-session='s-gone']").click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions/s-gone/restore").length).toBe(1);
});

test("@qf:B36 with the switch off the session screens send the reader to the forms", async ({ page }) => {
  const fake = new QuestionnaireFake();
  fake.v2 = false;
  await open(page, fake, "/questionnaire?edit=int1");
  await expect(page).toHaveURL(/\/questionnaires$/);
});

test("@qf:A18 @qf:A8 @qf:B1 @qf:B3 @qf:B30 @qf:B31 @qf:D2 @qf:D3 @qf:B38 a session with only a guest, on the workshop's primary form", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/new");
  const sheet = page.locator("[data-start-sheet]");
  await expect.poll(() => fake.calledWith("GET", "/questionnaire/form-for").some((c) => c.query.get("designWorkshopId") === "dw1")).toBe(true);
  await sheet.locator("[data-searchable-select]").nth(1).click();
  await expect(page.getByText("This workshop’s forms · Workshop interview")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(sheet.getByRole("group", { name: "Mode" }).getByRole("button")).toHaveText(["Individual", "Group"]);
  await sheet.getByRole("button", { name: "Someone else" }).click();
  await page.getByRole("dialog").locator("[data-guest-name]").fill("Shopper at Johari Bazaar");
  await page.getByRole("dialog").locator("[data-guest-save]").click();
  await expect(sheet.locator("[data-start-guest='GUEST']")).toContainText("Shopper at Johari Bazaar");
  await sheet.getByRole("group", { name: "Record by" }).getByRole("button", { name: "Question" }).click();
  await expect(sheet.locator("[data-title-preview]")).toContainText("Bagru");
  await sheet.getByRole("button", { name: "Start session" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions").length, { timeout: 15_000 }).toBe(1);
  const body = fake.calledWith("POST", "/questionnaire/sessions")[0].body as Record<string, unknown>;
  expect(body).toMatchObject({ questionnaireId: "f1", designWorkshopId: "dw1", participants: [], respondents: [{ name: "Shopper at Johari Bazaar", kind: "GUEST" }], recordBy: "QUESTION" });
  expect(body).not.toHaveProperty("title");
  await expect(page).toHaveURL(/\/questionnaire\/sessions\/s-new/, { timeout: 15_000 });
});

test("@qf:B11 @qf:D4 @qf:B13 @qf:D1 @qf:C5 the read view's grid marks recorded, typed and overridden cells, and an admin sets an override from the take sheet", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/s-1/view");
  const grid = page.locator("[data-coverage-grid]");
  await expect(grid.getByRole("button", { name: "A Giriraj Prasad Chhipa: Recorded" })).toHaveText("●");
  await expect(grid.getByRole("button", { name: "A Shopper at Johari Bazaar: Typed · Add a recording?" })).toHaveText("✎ 1/2");
  await expect(grid.getByRole("button", { name: "B Giriraj Prasad Chhipa: Needs review" })).toHaveText("?");
  await page.goto("/questionnaire/sessions/s-1");
  await expect(page.locator("[data-coverage-grid]")).toHaveCount(0);
  await openSection(page, "A");
  await page.locator("[data-question='A1'] [data-question-state='SECTION_TAKE']").click();
  const override = page.locator("[data-section-override]");
  await override.getByRole("button", { name: "Marked complete" }).click();
  await expect.poll(() => fake.calledWith("PUT", "/questionnaire/completion").length).toBe(1);
  expect(fake.calledWith("PUT", "/questionnaire/completion")[0].body).toEqual({ artisanId: "a1", sectionId: "s1", status: "COMPLETED" });
});

test("@qf:A11 @qf:B19 @qf:B20 @qf:A20 @qf:B21 someone else's answer is locked with who answered; a group answer and its note save", async ({ page }) => {
  const fake = new QuestionnaireFake();
  fake.role = "DESIGNER";
  fake.sessions[0].researchers = [
    { userId: OTHER.id, name: OTHER.name, role: "LEAD" },
    { userId: ME.id, name: ME.name, role: "CONTRIBUTOR" }
  ];
  await open(page, fake, "/questionnaire/sessions/s-1");
  await openSection(page, "A");
  await typeAnswer(page, "A1");
  await typeAnswer(page, "A2");
  const a1 = page.locator("[data-answer-box='l1']");
  await a1.locator("[data-searchable-select]").first().click();
  await page.getByRole("option", { name: "Giriraj Prasad Chhipa" }).click();
  await expect(a1.locator("[role=textbox]")).toHaveAttribute("aria-readonly", "true");
  await expect(a1.locator("[data-p15]")).toHaveText("Answered by Priya. Only they or a lead can change it.");
  await a1.locator("[data-history]").click();
  await expect(page.locator("[data-answer-history]")).toContainText("Wooden blocks");
  await expect(page.locator("[data-answer-history]")).toContainText("Blocks");
  await page.getByRole("button", { name: "OK", exact: true }).click();
  const a2 = page.locator("[data-answer-box='l2']");
  await a2.getByRole("button", { name: "Add note" }).click();
  await a2.locator("[data-answer-note]").fill("Asked twice");
  await a2.locator("[role=textbox]").fill("Carved locally");
  await a2.locator("[role=textbox]").blur();
  await expect.poll(() => fake.calledWith("PUT", "/questionnaire/answers").length).toBeGreaterThan(0);
  const items = (fake.calledWith("PUT", "/questionnaire/answers").at(-1)!.body as { items: Record<string, unknown>[] }).items;
  expect(items).toEqual([
    expect.objectContaining({ artisanId: "a1", questionLineageId: "l2", text: "Carved locally", attribution: "GROUP_SHARED", note: "Asked twice" }),
    expect.objectContaining({ respondentId: "r1", questionLineageId: "l2", text: "Carved locally", attribution: "GROUP_SHARED", note: "Asked twice" })
  ]);
});

test("@qf:B22 @qf:C2 @qf:B23 @qf:C3 @qf:B18 @qf:B40 a take's transcript is offered as an answer; removed takes restore; a take has a history", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await fake.install(page);
  let holdStructure = false;
  let heldStructureReads = 0;
  let releaseStructure!: () => void;
  const structureReleased = new Promise<void>((resolve) => (releaseStructure = resolve));
  await page.route(/\/api\/questionnaire\/forms\/[^/?]+\/structure(\?|$)/, async (route) => {
    if (holdStructure) {
      heldStructureReads += 1;
      await structureReleased;
    }
    await route.fallback();
  });
  await page.goto("/questionnaire/sessions/s-1");
  await openSection(page, "A");
  await page.locator("[data-question='A1'] [data-question-state='SECTION_TAKE']").click();
  const sheet = page.locator("[data-take-sheet]");
  await expect(sheet).toContainText("Nandini");
  await page.getByRole("button", { name: "History" }).first().click();
  await expect(page.locator("[data-take-history]")).toContainText("moved");
  await page.getByRole("button", { name: "Show removed takes" }).click();
  holdStructure = true;
  await page.locator("[data-removed-takes]").getByRole("button", { name: "Restore" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/recordings/rec-gone/restore").length).toBe(1);
  await expect.poll(() => heldStructureReads).toBeGreaterThan(0);
  await page.locator("[data-use-take]").click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/recordings/rec-1/answer-proposals").length).toBe(1);
  await expect(page.locator("[data-proposal-note]")).toContainText("1 answers suggested");
  const a2 = page.locator("[data-answer-box='l2']");
  await expect(a2.locator("[data-use-as-answer]")).toContainText("My uncle carves them in Pethapur.");
  holdStructure = false;
  releaseStructure();
  await a2.locator("[data-use-as-answer]").getByRole("button", { name: "Use as answer" }).click();
  await a2.locator("[role=textbox]").focus();
  await a2.locator("[role=textbox]").blur();
  await expect.poll(() => fake.calledWith("PUT", "/questionnaire/answers").length).toBeGreaterThan(0);
  const items = (fake.calledWith("PUT", "/questionnaire/answers").at(-1)!.body as { items: Record<string, unknown>[] }).items;
  expect(items[0]).toMatchObject({ questionLineageId: "l2", text: "My uncle carves them in Pethapur.", origin: "TRANSCRIPT", sourceRecordingId: "rec-1" });
});

test("@qf:A19 @qf:B7 Finish reports the required questions unanswered and still finishes", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/s-1");
  await page.locator("[data-review-link]").click();
  await expect(page.locator("[data-review-summary]")).toContainText("questions answered");
  await page.locator("[data-review-finish-button]").click();
  const prompt = page.locator("[data-prompt='FINISH']");
  await expect(page.getByRole("dialog")).toContainText("required questions unanswered.");
  await prompt.getByRole("button", { name: "Finish" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions/s-1/finish").length).toBe(1);
});

test("@qf:B8 continue another day opens the next session", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/s-1");
  await sessionMenu(page, "Continue another day");
  await page.getByRole("dialog").getByRole("button", { name: "Start" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions/continue").length).toBe(1);
  expect(fake.calledWith("POST", "/questionnaire/sessions/continue")[0].body).toMatchObject({ fromSessionId: "s-1", artisanIds: ["a1"], split: "ONE" });
  await expect(page).toHaveURL(/\/questionnaire\/sessions\/s-next$/);
});

test("@qf:B26 @qf:C6 the artisan's Questionnaire tab: timeline across researchers, by question, CSV", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/artisans/a1?tab=questionnaire");
  const record = page.locator("[data-artisan-record]");
  await expect(record).toContainText("2nd Craft Toolkit");
  await expect(record).toContainText("1 of 2 sections");
  await expect(record.locator("[data-timeline]")).toContainText("Priya Shah");
  await expect(record.locator("[data-timeline]")).toContainText("Nandini Rao");
  await record.getByRole("button", { name: "By question" }).click();
  await expect(record).toContainText("Wooden blocks");
  await expect(record.getByRole("link", { name: "Export CSV" })).toHaveAttribute("href", /\/api\/artisans\/a1\/record\.csv\?questionnaireId=f1/);
});

function bundleFile(): Buffer {
  return gzipSync(
    Buffer.from(
      JSON.stringify({
        v: 2,
        bundleId: "0123456789abcdef0123456789abcdef",
        createdAt: "2026-10-22T05:00:00+05:30",
        portal: "documentation-portal",
        form: { title: "2nd Craft Toolkit (copy)", description: null, kind: "WORKSHOP_INTERVIEW" },
        sections: [{ code: "A", title: "Tools", sortOrder: 1 }],
        questions: [{ sectionCode: "A", prompt: "Which tools do you use?", helpText: null, isRequired: true, artisanField: null, questionCode: null, sortOrder: 1 }]
      })
    )
  );
}

test("@qf:A10 Open bundle reads a Field Repository bundle and Add makes it a new form", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires");
  await page.locator("[data-bundle-input]").setInputFiles({ name: "FieldRepository_Questionnaire_2026-10-22_Toolkit_Handoff.frwq", mimeType: "application/octet-stream", buffer: bundleFile() });
  const prompt = page.locator("[data-prompt='P17']");
  await expect(page.getByRole("dialog")).toContainText("A Field Repository colleague sent ‘2nd Craft Toolkit (copy)’ (1 sections).");
  await prompt.getByRole("button", { name: "Add" }).click();
  await expect.poll(() => fake.calledWith("POST", /^\/questionnaires\/fnew1\/sections\/[^/]+\/questions$/).length).toBe(1);
  expect(fake.calledWith("POST", "/questionnaires")[0].body).toMatchObject({ title: "2nd Craft Toolkit (copy)", kind: "WORKSHOP_INTERVIEW" });
});

test("@qf:A13 the forms library: Mine, Shared and Workshop tabs, and an admin restores a deleted form", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires");
  const tabs = page.locator("[data-forms-tabs]");
  await expect(page.getByRole("button", { name: "New form" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Open bundle" })).toBeVisible();
  await expect(page.getByText("2nd Craft Toolkit").first()).toBeVisible();
  await tabs.getByRole("button", { name: "Shared" }).click();
  await expect(page.getByText("Market survey 2026").first()).toBeVisible();
  await tabs.getByRole("button", { name: "Deleted" }).click();
  await expect(page.getByText("Old baseline").first()).toBeVisible();
  await page.getByRole("button", { name: /Restore/ }).first().click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaires/fold/restore").length).toBe(1);
});

test("@qf:B25 the inbox lists what needs sorting out", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/inbox");
  await expect(page.getByText("Empty session").first()).toBeVisible();
});

test("@qf:B12 workshop coverage asks by the design workshop, never by a capped artisan list", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/coverage");
  await expect(page.locator("[data-coverage-grid]")).toBeVisible();
  await expect.poll(() => fake.calledWith("GET", "/questionnaire/coverage").length).toBeGreaterThan(0);
  const query = fake.calledWith("GET", "/questionnaire/coverage")[0].query;
  expect(query.get("designWorkshopId")).toBe("dw1");
  expect(query.has("artisanIds")).toBe(false);
  expect(fake.calledWith("GET", "/artisans")).toHaveLength(0);
});

test("@qf:A1 @qf:A6 the pro-forma downloads under its generated name, and a designer starts their own form", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download pro-forma" }).click();
  expect((await download).suggestedFilename()).toBe("DesignWorkshop_Questionnaire_Pro-Forma.xlsx");
  await page.locator("[data-new-form]").click();
  await page.locator("input[name='title']").fill("Dyers of Bagru");
  await page.getByRole("button", { name: "Create questionnaire" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaires").length).toBe(1);
  expect(fake.calledWith("POST", "/questionnaires")[0].body).toMatchObject({ title: "Dyers of Bagru" });
  await expect(page).toHaveURL(/\/questionnaires\/fnew1$/);
});

test("@qf:A3 @qf:A7 @qf:B29 a form's workbook and question set download, an admin publishes it to everyone, and the corpus is linked", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires/f1");
  let download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download .xlsx" }).click();
  expect((await download).suggestedFilename()).toBe("DesignWorkshop_Questionnaire_2026-10-22_2nd-Craft-Toolkit_Export.xlsx");
  download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download question set" }).click();
  expect((await download).suggestedFilename()).toBe("DesignWorkshop_Questionnaire_2026-10-22_2nd-Craft-Toolkit_Questions.xlsx");
  await page.getByRole("button", { name: "Publish as the standard form" }).click();
  await expect.poll(() => fake.calledWith("PATCH", "/questionnaires/f1").length).toBe(1);
  expect(fake.calledWith("PATCH", "/questionnaires/f1")[0].body).toEqual({ isShared: true });
  await expect(page.locator("[data-corpus='answers']")).toHaveAttribute("href", "/api/questionnaire/corpus.csv?questionnaireId=f1&kind=answers");
  await expect(page.locator("[data-corpus='recordings']")).toHaveAttribute("href", "/api/questionnaire/corpus.csv?questionnaireId=f1&kind=recordings");
});

test("@qf:C7 a content admin merges one sitting into another session", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/s-1");
  await sessionMenu(page, "Merge into another session");
  const dialog = page.getByRole("dialog");
  await dialog.locator("[data-searchable-select]").first().click();
  await page.getByRole("option", { name: "Interview_2026-10-21_Bagru_Second-Sitting" }).click();
  await dialog.getByRole("button", { name: "Merge", exact: true }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions/s-1/merge-into/s-2").length).toBe(1);
  await expect(page).toHaveURL(/\/questionnaire\/sessions\/s-2$/);
});

test("@qf:B2 an open session with the same artisan today is offered to join instead (P1)", async ({ page }) => {
  const fake = new QuestionnaireFake();
  fake.openMatch = { id: "s-1", title: "Interview_2026-10-22_Bagru", startedAt: "2026-10-22T05:00:00Z", researcher: { id: OTHER.id, name: OTHER.name }, artisanNames: ["Giriraj"] };
  await open(page, fake, "/questionnaire/sessions/new?artisanId=a1");
  await page.locator("[data-start-sheet]").getByRole("button", { name: "Start session" }).click();
  await expect(page.locator("[data-prompt='P1']")).toBeVisible();
  await expect(page.getByRole("dialog")).toContainText("Priya Shah started one with Giriraj");
  await page.locator("[data-prompt='P1']").getByRole("button", { name: "Join" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions/s-1/researchers").length).toBe(1);
  await expect(page).toHaveURL(/\/questionnaire\/sessions\/s-1$/);
  expect(fake.calledWith("POST", "/questionnaire/sessions").length).toBe(0);
});

test("@qf:Q1 the start sheet keeps Record by in place while an artisan's consent loads late, and holds Start until it arrives", async ({ page }) => {
  const fake = new QuestionnaireFake();
  let release: () => void = () => undefined;
  const held = new Promise<void>((resolve) => {
    release = resolve;
  });
  await fake.install(page);
  await page.route(/\/api\/artisans\/a1\/consent$/, async (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    await held;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ artisanId: "a1", purpose: "EXTERNAL_PROCESSING", state: "NOT_RECORDED", basis: null, source: null, recordedAt: null })
    });
  });
  await page.goto("/questionnaire/sessions/new?artisanId=a1");
  const sheet = page.locator("[data-start-sheet]");
  const question = sheet.getByRole("group", { name: "Record by" }).getByRole("button", { name: "Question" });
  const start = sheet.getByRole("button", { name: "Start session" });
  await expect(question).toBeVisible();
  await expect(sheet.locator("[data-consent-pending='a1']")).toHaveCount(1);
  await expect(start).toBeDisabled();
  await expect(sheet.locator("[data-coverage-pending]")).toHaveCount(0);
  await expect(sheet.locator("[data-provenance-pending]")).toHaveCount(0);
  await tapIgnoredWhileSettling(page, sheet, question);
  const before = await question.boundingBox();
  release();
  await expect(sheet.locator("[data-consent-pending]")).toHaveCount(0);
  await expect(sheet.locator("[data-consent-question='a1']")).toBeVisible();
  expect(await question.boundingBox()).toEqual(before);
  await question.click();
  await expect(question).toHaveAttribute("aria-pressed", "true");
  await expect(start).toBeEnabled();
  await start.click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions").length, { timeout: 15_000 }).toBe(1);
  expect(fake.calledWith("POST", "/questionnaire/sessions")[0].body).toMatchObject({ recordBy: "QUESTION" });
});

test("@qf:B33 @qf:C4 a refused artisan's consent shows on the start sheet and can be switched back on", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/new?artisanId=a2");
  await expect(page.locator("[data-start-sheet]")).toContainText("Recordings of Meena are not sent to outside services: consent was refused.");
  await page.getByRole("button", { name: "Switch back on" }).click();
  await expect.poll(() => fake.calledWith("POST", "/artisans/a2/consent").length).toBe(1);
  expect(fake.calledWith("POST", "/artisans/a2/consent")[0].body).toMatchObject({ state: "GRANTED" });
});

test("@qf:B27 a reviewer approves a session from its read view", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/s-1/view");
  await page.getByRole("button", { name: "Approve" }).click();
  await expect.poll(() => fake.calledWith("POST", "/review/questionnaire/s-1/approve").length).toBe(1);
});

const WORKBOOK = { name: "Bagru_dyers.xlsx", mimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", buffer: Buffer.from("PK workbook") };

test("@qf:A2 a hand-filled workbook becomes a form, and its answers come in as sittings", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires");
  await page.getByRole("button", { name: "Upload workbook" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.locator("input[type=file]").setInputFiles(WORKBOOK);
  await dialog.getByRole("button", { name: "Upload questionnaire" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaires/upload").length).toBe(1);
  await expect(page.getByText("answers imported")).toBeVisible();
  await expect(page.getByText("sittings recorded from the sheet")).toBeVisible();
});

test("@qf:A4 a re-upload edits the form under the keep-old-wording rule and says what it did", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires/f1");
  await page.getByRole("button", { name: "Re-upload" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.locator("input[type=file]").setInputFiles(WORKBOOK);
  await dialog.getByRole("button", { name: "Upload and apply" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaires/f1/upload").length).toBe(1);
  await expect(page.getByText("reworded into new questions")).toBeVisible();
});

test("@qf:A5 a form is reused as a template: its questions, no answers", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires/f1");
  await page.getByRole("button", { name: "Reuse at another workshop" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Create the reuse" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaires/f1/reuse").length).toBe(1);
  await expect(page.getByText("questions copied")).toBeVisible();
});

test("@qf:C9 the start sheet fills the device's location in the Captured at card beside the typed place", async ({ page, context }) => {
  const fake = new QuestionnaireFake();
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 26.82, longitude: 75.55, accuracy: 12 });
  await open(page, fake, "/questionnaire/sessions/new?artisanId=a1");
  const sheet = page.locator("[data-start-sheet]");
  await expect(sheet.locator('[data-session-place] input[name="latitude"]')).toHaveValue(/^26\.82/, { timeout: 20_000 });
  await sheet.getByRole("button", { name: "Start session" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions").length).toBe(1);
  expect(fake.calledWith("POST", "/questionnaire/sessions")[0].body).toMatchObject({ location: { latitude: 26.82, longitude: 75.55, accuracy: 12 } });
});

async function typeahead(page: Page, fake: QuestionnaireFake, scope: string, field: string, apiField: string, term: string, option: RegExp) {
  await page.locator(`${scope} [data-filter-field='${field}'] button`).first().click();
  await page.locator("[data-anchored-popover] input").last().fill(term);
  await expect
    .poll(() => fake.calledWith("GET", "/questionnaire/filters").some((c) => c.query.get("field") === apiField && c.query.get("q") === term))
    .toBe(true);
  await page.getByRole("option", { name: option }).click();
  await page.keyboard.press("Escape");
}

test("@qf:E1 @qf:E2 @qf:E5 @qf:E6 the recordings list shows each take's chips, a tap filters by one, and Back keeps it", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire");
  await page.locator("[data-sessions-more]").click();
  await page.locator("[data-recordings-link]").click();
  await expect(page).toHaveURL(/\/questionnaire\/recordings$/);
  const row = page.locator("[data-recording-row='rec-1']");
  const chips = row.locator("[data-recording-chips]");
  await expect(chips).toContainText("A · Tools");
  await expect(chips).toContainText("2nd Craft Toolkit");
  await expect(chips).toContainText("Meena Devi · present");
  await expect(chips).toContainText("22 Oct 2026");
  await expect(chips).toContainText("Bagru block printing 2026");
  await expect(chips).toContainText("Hindi");
  await expect(chips).toContainText("1:32");
  await chips.locator("[data-chip-filter='artisanId=a2']").click();
  await expect.poll(() => fake.calledWith("GET", "/questionnaire/recordings").some((c) => c.query.get("artisanId") === "a2")).toBe(true);
  await expect(page).toHaveURL(/artisanId=a2/);
  await expect(page.locator("[data-active-filter='artisanId=a2']")).toContainText("Meena Devi · present");
  await expect(chips.locator("[data-chip-filter='artisanId=a2']")).toHaveAttribute("aria-pressed", "true");
  await page.locator("[data-filter-bar]").getByRole("searchbox").fill("Pethapur");
  await expect.poll(() => fake.calledWith("GET", "/questionnaire/recordings").some((c) => c.query.get("q") === "Pethapur" && c.query.get("artisanId") === "a2")).toBe(true);
  await expect(row).toBeVisible();
  await row.getByRole("link").first().click();
  await expect(page).toHaveURL(/\/questionnaire\/sessions\/s-1\/view/);
  await page.goBack();
  await expect(page).toHaveURL(/artisanId=a2/);
  await expect(page.locator("[data-active-filter='artisanId=a2']")).toBeVisible();
});

test("@qf:E4 the forms library and a form's own sessions narrow by the shared filters", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaires?artisanId=a1");
  await expect.poll(() => fake.calledWith("GET", "/questionnaires").some((c) => c.query.get("artisanId") === "a1")).toBe(true);
  await expect(page.locator("[data-active-filter='artisanId=a1']")).toContainText("Giriraj Prasad Chhipa");
  await expect(page.getByText("Market survey 2026")).toHaveCount(0);
  await page.goto("/questionnaires/f1");
  const sessions = page.locator("[data-form-sessions]");
  await expect(sessions.locator("[data-form-session-list]")).toContainText("Second-Sitting");
  await sessions.locator("[data-filters-toggle]").click();
  await sessions.locator("[data-filter-pill='source=APP']").click();
  await expect
    .poll(() => fake.calledWith("GET", "/questionnaire/sessions").some((c) => c.query.get("questionnaireId") === "f1" && c.query.get("source") === "APP"))
    .toBe(true);
  await expect(page).toHaveURL(/\/questionnaires\/f1\?source=APP/);
  await sessions.locator("[data-form-session-list] [data-chip-filter='languageCode=hi']").first().click();
  await expect(page).toHaveURL(/languageCode=hi/);
  await typeahead(page, fake, "[data-filters-panel]", "researcherId", "researchers", "Priya", /Priya Shah/);
  await expect
    .poll(() => fake.calledWith("GET", "/questionnaire/sessions").some((c) => c.query.get("questionnaireId") === "f1" && c.query.get("researcherId") === "u-other"))
    .toBe(true);
});

test("@qf:Q2 @qf:Q5 the session is an accordion of sections that counts questions, and opening one scrolls its header under the session header", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await page.setViewportSize({ width: 360, height: 640 });
  await open(page, fake, "/questionnaire/sessions/s-1");
  await expect(page.locator("[data-question-progress]")).toHaveText("2 of 3 questions");
  await expect(page.locator("[data-section='A'] > button")).toHaveAttribute("aria-label", "Section A, Tools, 2 of 2 · In the section take");
  await expect(page.locator("[data-section-body]")).toHaveCount(0);
  await openSection(page, "B");
  await expect(page.locator("[data-question='B1'] [data-question-state='NONE']")).toHaveText("Not asked");
  await openSection(page, "A");
  await expect(page.locator("[data-section-body='B']")).toHaveCount(0);
  await expect(page.locator("[data-question='A1'] [data-question-state='SECTION_TAKE']")).toHaveText("In the section take");
  await expect(page.locator("[data-question='A2'] [data-question-state='SECTION_TAKE']")).toHaveText("In the section take");
  await expect(page.getByRole("switch", { name: "Type answers" })).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Section A actions" })).toBeVisible();
  const offsets = await page.evaluate(() => {
    const header = parseFloat(getComputedStyle(document.querySelector("[data-session-header]")!).height);
    const margin = parseFloat(getComputedStyle(document.querySelector("[data-section='A']")!).scrollMarginTop);
    return { header: Math.ceil(header), margin };
  });
  expect(offsets.margin).toBe(offsets.header);
  const row = page.getByRole("region", { name: "Section A actions" }).locator("[data-button-row]");
  const [record, upload] = [row.locator("[data-record-button]"), row.locator("[data-upload-button]")];
  const [r, u] = [await record.boundingBox(), await upload.boundingBox()];
  expect(Math.round(r!.width)).toBe(Math.round(u!.width));
  expect(Math.round(r!.height)).toBe(Math.round(u!.height));
  expect(Math.round(r!.y)).toBe(Math.round(u!.y));
});

test("@qf:Q1 @qf:Q8 the session menu leads with Record by, keeps its order, and a change is saved on the session", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await open(page, fake, "/questionnaire/sessions/s-1");
  await page.getByRole("button", { name: "Session options" }).click();
  const menu = page.locator("[data-session-actions]");
  await expect(menu.locator("[data-record-by]")).toContainText("Applies to this session");
  await expect(menu.getByRole("menuitem")).toHaveText([
    "Edit details",
    "Add researcher",
    "Join code and QR",
    "Read view",
    "Continue another day",
    "Merge into another session",
    "Delete session"
  ]);
  await menu.getByRole("button", { name: "Question" }).click();
  await expect.poll(() => fake.calledWith("PATCH", "/questionnaire/sessions/s-1").length).toBe(1);
  expect(fake.calledWith("PATCH", "/questionnaire/sessions/s-1")[0].body).toEqual({ version: 2, recordBy: "QUESTION" });
  await page.keyboard.press("Escape");
  await openSection(page, "B");
  const b1 = page.locator("[data-question='B1']");
  await expect(b1.locator("[data-record-button]")).toHaveText("Record");
  await expect(b1.locator("[data-upload-button]")).toHaveText("Upload");
  await expect(page.locator("[data-dock]")).toHaveCount(0);
  await b1.getByRole("button", { name: "More for B1" }).click();
  await expect(page.locator("[data-question-menu='B1']").getByRole("menuitem")).toHaveText(["Type an answer"]);
});

test("the take sheet leaves fill from recording out when the reader may not draft from the transcript", async ({ page }) => {
  const fake = new QuestionnaireFake();
  const view: Record<string, unknown> = { ...new TranscriptFake().view, mediaId: "m-rec-1", status: "READY" };
  view.permissions = { ...(view.permissions as Record<string, boolean>), autodraft: false };
  let read = 0;
  await fake.install(page);
  await page.route(/\/api\/transcripts\/m-rec-1(\?.*)?$/, (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    read += 1;
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(view) });
  });
  await page.goto("/questionnaire/sessions/s-1");
  await openSection(page, "A");
  await page.locator("[data-question='A1'] [data-question-state='SECTION_TAKE']").click();
  const row = page.locator("[data-take-sheet] [data-take-row='rec-1']");
  await row.locator("[data-take-play]").click();
  await expect(row.locator("[data-take-region='clip-rec-1'] [data-testid='preview-controls']")).toBeVisible();
  await expect.poll(() => read).toBeGreaterThan(1);
  await expect(row.locator("[data-fill-from-recording]")).toHaveCount(0);
});
