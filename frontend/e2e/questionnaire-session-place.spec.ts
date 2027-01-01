import { expect, test, type Page } from "@playwright/test";

import { fieldSelect, openCapturedAt, pick, serveAddressReference } from "./fixtures/location";
import { NO_WORKSHOP_LABEL, WORKSHOP_LABEL } from "@/lib/questionnairePortal";
import { QuestionnaireFake, WORKSHOP } from "./support/qv2Fake";

const SHOTS = process.env.E2E_SHOT_DIR ?? "test-results/questionnaire-session-place";
const WIDTHS = [390] as const;

test.describe.configure({ mode: "serial" });

for (const width of WIDTHS) {
  test(`a new session fills its place from this device in the Captured at card and its crafts from the artisan at ${width}`, async ({ page, context }) => {
    await page.setViewportSize({ width, height: 1100 });
    await context.grantPermissions(["geolocation"]);
    await context.setGeolocation({ latitude: 26.8105, longitude: 75.5466, accuracy: 12 });
    const fake = new QuestionnaireFake();
    await fake.install(page);
    await page.goto("/questionnaire/sessions/new?artisanId=a1");
    const sheet = page.locator("[data-start-sheet]");
    const place = sheet.locator("[data-session-place]");
    await expect(place.getByText("Captured at", { exact: true })).toBeVisible();
    await expect(place.locator('input[name="latitude"]')).toHaveValue(/^26\.81/, { timeout: 20_000 });
    await expect(place.locator('input[name="longitude"]')).toHaveValue(/^75\.54/);
    await expect(sheet.locator("[data-session-crafts-field]")).toContainText("Hand Block Printing");
    const box = await place.boundingBox();
    expect(box && box.x + box.width).toBeLessThanOrEqual(width);
    await place.screenshot({ path: `${SHOTS}/new-session-captured-at-${width}.png` });
    await sheet.getByRole("button", { name: "Start session" }).click();
    await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions").length, { timeout: 15_000 }).toBe(1);
    expect(fake.calledWith("POST", "/questionnaire/sessions")[0].body).toMatchObject({
      location: { latitude: 26.8105, longitude: 75.5466, accuracy: 12 },
      crafts: ["Hand Block Printing"],
      craftsByHand: []
    });
  });

  test(`editing a session pre-fills its saved location and crafts and saves a change at ${width}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1100 });
    const fake = new QuestionnaireFake();
    Object.assign(fake.sessions[0], {
      place: "Sanganer",
      crafts: ["Hand Block Printing", "Weaving"],
      craftsByHand: ["Weaving"],
      location: { latitude: 26.8213, longitude: 75.7849, accuracy: 9, placeName: "Sanganer", state: null, district: null, village: "Sanganer" }
    });
    await fake.install(page);
    await page.goto("/questionnaire/sessions/s-1");
    await page.getByRole("button", { name: "Session options" }).click();
    await page.locator("[data-session-actions]").getByRole("menuitem", { name: "Edit details" }).click();
    const dialog = page.getByRole("dialog");
    const place = dialog.locator("[data-session-place]");
    await expect(place.getByLabel("Place", { exact: true })).toHaveValue("Sanganer");
    await expect(place.locator('input[name="latitude"]')).toHaveValue("26.8213");
    await expect(place.locator('input[name="village"]')).toHaveValue("Sanganer");
    await expect(dialog.locator("[data-session-crafts-field]")).toContainText("Weaving");
    await dialog.screenshot({ path: `${SHOTS}/edit-session-captured-at-${width}.png` });
    await place.getByText("Captured at", { exact: true }).click();
    await place.locator('input[name="latitude"]').fill("26.9");
    await dialog.getByRole("button", { name: "Save" }).click();
    await expect.poll(() => fake.calledWith("PATCH", "/questionnaire/sessions/s-1").length).toBe(1);
    expect(fake.calledWith("PATCH", "/questionnaire/sessions/s-1")[0].body).toMatchObject({
      place: "Sanganer",
      location: { latitude: 26.9, longitude: 75.7849, village: "Sanganer" }
    });
  });
}

test("a state that does not fit the workshop is named, and only a press changes it", async ({ page }) => {
  const fake = new QuestionnaireFake();
  await fake.install(page);
  await page.goto("/questionnaire/sessions/new?artisanId=a1");
  const place = page.locator("[data-start-sheet] [data-session-place]");
  const state = place.locator('input[name="state"]');
  const district = place.locator('input[name="district"]');
  const notice = place.getByRole("status").locator("[data-address-differs]");
  await expect(state).toHaveValue("Rajasthan");
  await expect(district).toHaveValue("Jaipur");
  await expect(notice).toHaveCount(0);
  await expect(place.getByText("From the workshop. Check it.")).toBeVisible();

  await pick(page, "State", "Gujarat");
  await expect(place.getByText("From the workshop. Check it.")).toHaveCount(0);
  await expect(notice).toContainText("The address here is Gujarat, but the workshop Bagru block printing 2026 is in Jaipur, Rajasthan.");
  await expect(state).toHaveValue("Gujarat");
  const town = place.getByLabel("Place", { exact: true });
  const title = page.locator("[data-start-sheet] [data-title-preview]");
  await expect(town).toHaveValue("");
  await expect(title).toContainText("Gujarat");
  await expect(title).not.toContainText("Bagru");
  await notice.getByRole("button", { name: "Keep mine" }).click();
  await expect(notice).toHaveCount(0);
  await expect(state).toHaveValue("Gujarat");
  await expect(town).toHaveValue("");

  await pick(page, "State", "Kerala");
  await expect(notice).toContainText("The address here is Kerala");
  await notice.getByRole("button", { name: "Take the workshop's address" }).click();
  await expect(notice).toHaveCount(0);
  await expect(state).toHaveValue("Rajasthan");
  await expect(district).toHaveValue("Jaipur");
  await expect(town).toHaveValue("Bagru");
  await expect(title).toContainText("Bagru");
  await page.locator("[data-start-sheet]").getByRole("button", { name: "Start session" }).click();
  await expect.poll(() => fake.calledWith("POST", "/questionnaire/sessions").length, { timeout: 15_000 }).toBe(1);
});

test("a typed town stays beside any address, and an edited address takes the workshop's town with it", async ({ page }) => {
  const fake = new QuestionnaireFake();
  Object.assign(fake.sessions[0], { place: "Bagru", location: { latitude: 26.8, longitude: 75.5, state: "Rajasthan", district: "Jaipur" } });
  await fake.install(page);
  await page.goto("/questionnaire/sessions/new?artisanId=a1");
  const town = page.locator("[data-start-sheet]").getByLabel("Place", { exact: true });
  await expect(town).toHaveValue("Bagru");
  await town.fill("Bagr");
  await town.fill("Bagru");
  await pick(page, "State", "Gujarat");
  await expect(page.locator("[data-address-differs]")).toHaveCount(1);
  await expect(town).toHaveValue("Bagru");

  await page.goto("/questionnaire/sessions/s-1");
  await page.getByRole("button", { name: "Session options" }).click();
  await page.locator("[data-session-actions]").getByRole("menuitem", { name: "Edit details" }).click();
  const dialog = page.getByRole("dialog").first();
  await expect(dialog.getByLabel("Place", { exact: true })).toHaveValue("Bagru");
  await fieldSelect(page, "State").click();
  const open = page.locator("[data-anchored-popover]").last();
  await open.getByRole("combobox").fill("Gujarat");
  await open.getByRole("option", { name: "Gujarat", exact: true }).first().click();
  await expect(dialog.getByLabel("Place", { exact: true })).toHaveValue("");
  await dialog.getByRole("button", { name: "Save", exact: true }).click();
  await expect.poll(() => fake.calledWith("PATCH", "/questionnaire/sessions/s-1").length).toBe(1);
  expect(fake.calledWith("PATCH", "/questionnaire/sessions/s-1")[0].body).toMatchObject({ place: "Gujarat", location: { state: "Gujarat" } });
});

const DHARWAD = {
  ...WORKSHOP, id: "w-dharwad", title: "Dharwad kasuti 2026", place: "Dharwad", clusterName: "Dharwad", district: "Dharwad", state: "Karnataka",
  location: { village: "Dharwad", district: "Dharwad", state: "Karnataka" }, startDate: "2026-09-01", createdAt: "2026-09-01T00:00:00Z"
};
const HERE = { state: "Rajasthan", district: "Jaipur", village: "", pincode: "", latitude: "", longitude: "" };
const THEIRS = { ...HERE, state: "Karnataka", district: "Dharwad" };

async function standing(page: Page): Promise<typeof HERE> {
  const place = page.locator("[data-start-sheet] [data-session-place]");
  const read = (name: string) => place.locator(`input[name="${name}"]`).inputValue();
  return {
    state: await read("state"), district: await read("district"), village: await read("village"), pincode: await read("pincode"),
    latitude: await read("latitude"), longitude: await read("longitude")
  };
}

async function chooseWorkshop(page: Page, title: string) {
  await page.locator("[data-start-sheet]").getByRole("button", { name: WORKSHOP_LABEL, exact: true }).click();
  await page.locator("[data-anchored-popover]").last().getByRole("option", { name: title }).first().click();
}

test("whatever a person wrote of an address stays when another workshop is chosen", async ({ page }) => {
  test.slow();
  const fake = new QuestionnaireFake();
  fake.extraWorkshops = [DHARWAD];
  await fake.install(page);
  await serveAddressReference(page);
  const place = page.locator("[data-start-sheet] [data-session-place]");
  const notice = place.locator("[data-address-differs]");
  const write = (name: string, value: string) => place.locator(`input[name="${name}"]`).fill(value);
  const point = async () => {
    await openCapturedAt(page);
    await write("latitude", "26.8");
    await write("longitude", "75.7");
  };
  const rows: { part: string; edit: () => Promise<void>; after: typeof HERE }[] = [
    { part: "state", edit: () => pick(page, "State", "Gujarat"), after: { ...HERE, state: "Gujarat", district: "" } },
    { part: "district", edit: () => pick(page, "District", "Ajmer"), after: { ...HERE, district: "Ajmer" } },
    { part: "village", edit: () => write("village", "Sanganer"), after: { ...HERE, village: "Sanganer" } },
    { part: "pincode", edit: () => write("pincode", "302029"), after: { ...HERE, pincode: "302029" } },
    { part: "coordinates", edit: point, after: { ...HERE, latitude: "26.8", longitude: "75.7" } },
    {
      part: "all",
      edit: async () => {
        await write("village", "Sanganer");
        await write("pincode", "302029");
        await point();
      },
      after: { ...HERE, village: "Sanganer", pincode: "302029", latitude: "26.8", longitude: "75.7" }
    }
  ];
  for (const row of rows) {
    await test.step(row.part, async () => {
      await page.goto("/questionnaire/sessions/new?artisanId=a1");
      await expect.poll(() => standing(page)).toEqual(HERE);
      await row.edit();
      await chooseWorkshop(page, "Dharwad kasuti 2026");
      await expect(notice).toContainText("but the workshop Dharwad kasuti 2026 is in Dharwad, Karnataka.");
      expect(await standing(page)).toEqual(row.after);
      await chooseWorkshop(page, WORKSHOP.title);
      await chooseWorkshop(page, "Dharwad kasuti 2026");
      await expect(notice).toHaveCount(1);
      expect(await standing(page)).toEqual(row.after);
      await place.getByLabel("Place", { exact: true }).fill("Nirona");
      await notice.getByRole("button", { name: "Take the workshop's address" }).click();
      await expect(notice).toHaveCount(0);
      expect(await standing(page)).toEqual(THEIRS);
      await expect(place.getByLabel("Place", { exact: true })).toHaveValue("Dharwad");
      await expect(place.locator("[data-address-and-point]")).toHaveCount(0);
    });
  }
  await test.step("place", async () => {
    await page.goto("/questionnaire/sessions/new?artisanId=a1");
    await expect.poll(() => standing(page)).toEqual(HERE);
    const typed = place.getByLabel("Place", { exact: true });
    await typed.fill("Nirona");
    await chooseWorkshop(page, "Dharwad kasuti 2026");
    await expect(notice).toHaveCount(1);
    expect(await standing(page)).toEqual(HERE);
    await expect(typed).toHaveValue("Nirona");
    await notice.getByRole("button", { name: "Take the workshop's address" }).click();
    await expect.poll(() => standing(page)).toEqual(THEIRS);
    await expect(typed).toHaveValue("Dharwad");

    await chooseWorkshop(page, NO_WORKSHOP_LABEL);
    await expect.poll(() => standing(page)).toEqual({ ...HERE, state: "", district: "" });
    await typed.fill("Nirona");
    await chooseWorkshop(page, "Dharwad kasuti 2026");
    await expect.poll(() => standing(page)).toEqual(THEIRS);
    await expect(typed).toHaveValue("Nirona");
  });
});

test("a point the device measured stays beside the workshop's address, and the page says so", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 26.9, longitude: 75.8, accuracy: 5 });
  const fake = new QuestionnaireFake();
  fake.extraWorkshops = [DHARWAD];
  await fake.install(page);
  await serveAddressReference(page);
  await page.goto("/questionnaire/sessions/new?artisanId=a1");
  const place = page.locator("[data-start-sheet] [data-session-place]");
  const measured = { latitude: "26.9000000", longitude: "75.8000000" };
  await expect.poll(() => standing(page)).toEqual({ ...HERE, ...measured });
  await place.locator('input[name="village"]').fill("Sanganer");
  const taken = await place.locator('input[name="capturedAt"]').inputValue();
  await chooseWorkshop(page, "Dharwad kasuti 2026");
  await expect(place.locator("[data-address-differs]")).toHaveCount(1);
  expect(await standing(page)).toEqual({ ...HERE, ...measured, village: "Sanganer" });
  await place.getByRole("button", { name: "Take the workshop's address" }).click();
  await expect.poll(() => standing(page)).toEqual({ ...THEIRS, ...measured });
  expect(taken).not.toBe("");
  await expect(place.locator('input[name="capturedAt"]')).toHaveValue(taken);
  await expect(place.locator('input[name="accuracy"]')).toHaveValue("5.00");
  await expect(place.locator("[data-address-and-point]")).toHaveText("The address is from the workshop. The point was measured here by this device.");
});

test("an address without coordinates typed in Edit details is kept in the place, once, and coordinates save it as before", async ({ page }) => {
  const fake = new QuestionnaireFake();
  Object.assign(fake.sessions[0], { place: "Nirona", location: null });
  await fake.install(page);
  await serveAddressReference(page);
  const dialog = page.getByRole("dialog").first();
  const typed = dialog.getByLabel("Place", { exact: true });
  const edit = async () => {
    await page.goto("/questionnaire/sessions/s-1");
    await page.getByRole("button", { name: "Session options" }).click();
    await page.locator("[data-session-actions]").getByRole("menuitem", { name: "Edit details" }).click();
  };
  const choose = async (label: string, value: string) => {
    await fieldSelect(page, label).click();
    const open = page.locator("[data-anchored-popover]").last();
    await open.getByRole("combobox").fill(value);
    await open.getByRole("option", { name: value, exact: true }).first().click();
    await expect(fieldSelect(page, label)).toContainText(value);
  };
  const address = async () => {
    await choose("State", "Rajasthan");
    await choose("District", "Jaipur");
    await dialog.locator('input[name="village"]').fill("Sanganer");
    await dialog.locator('input[name="pincode"]').fill("302029");
  };
  const saved = async (count: number) => {
    await dialog.getByRole("button", { name: "Save", exact: true }).click();
    await expect.poll(() => fake.calledWith("PATCH", "/questionnaire/sessions/s-1").length).toBe(count);
    return fake.calledWith("PATCH", "/questionnaire/sessions/s-1")[count - 1].body;
  };
  const whole = "Nirona, Sanganer, Jaipur, Rajasthan, 302029";

  await edit();
  await address();
  await expect(dialog.getByText("Without a location below, this address is saved with the place. A pin needs a location.")).toBeVisible();
  const first = await saved(1);
  expect(first).toMatchObject({ place: whole });
  expect(first).not.toHaveProperty("location");

  await edit();
  await expect(typed).toHaveValue(whole);
  await address();
  expect(await saved(2)).toMatchObject({ place: whole });

  await edit();
  await typed.fill("N".repeat(190));
  await address();
  await dialog.getByRole("button", { name: "Save", exact: true }).click();
  await expect(dialog.getByText("The place is too long with this address. Shorten the place.")).toBeInViewport();
  await expect(typed).toHaveValue("N".repeat(190));
  expect(fake.calledWith("PATCH", "/questionnaire/sessions/s-1")).toHaveLength(2);

  await edit();
  await typed.fill("Nirona");
  await address();
  await openCapturedAt(page);
  await dialog.locator('input[name="latitude"]').fill("26.8");
  await dialog.getByRole("button", { name: "Save", exact: true }).click();
  await expect(typed).toBeVisible();
  expect(fake.calledWith("PATCH", "/questionnaire/sessions/s-1")).toHaveLength(2);
  await dialog.locator('input[name="longitude"]').fill("75.7");
  expect(await saved(3)).toMatchObject({
    place: "Nirona",
    location: { latitude: 26.8, longitude: 75.7, state: "Rajasthan", district: "Jaipur", village: "Sanganer", pincode: "302029" }
  });
});

test("closing Edit details asks before it throws away what was typed, and closes at once when nothing was", async ({ page }) => {
  const fake = new QuestionnaireFake();
  Object.assign(fake.sessions[0], { place: "Nirona", location: null });
  await fake.install(page);
  await serveAddressReference(page);
  await page.goto("/questionnaire/sessions/s-1");
  const dialog = page.getByRole("dialog", { name: "Edit details" });
  const question = page.getByRole("alertdialog", { name: "Unsaved changes" });
  const village = dialog.locator('input[name="village"]');
  const open = async () => {
    await page.getByRole("button", { name: "Session options" }).click();
    await page.locator("[data-session-actions]").getByRole("menuitem", { name: "Edit details" }).click();
    await expect(village).toBeVisible();
  };
  const ways = {
    escape: () => page.keyboard.press("Escape"),
    beside: () => page.mouse.click(5, 300),
    cancel: () => dialog.getByRole("button", { name: "Cancel", exact: true }).click()
  };

  for (const close of Object.values(ways)) {
    await open();
    await close();
    await expect(dialog).toHaveCount(0);
    await expect(question).toHaveCount(0);
  }

  await open();
  await village.fill("Sanganer");
  for (const close of Object.values(ways)) {
    await close();
    await expect(question).toBeVisible();
    await question.getByRole("button", { name: "Keep editing" }).click();
    await expect(question).toHaveCount(0);
    await expect(village).toHaveValue("Sanganer");
  }
  await page.keyboard.press("Escape");
  await question.getByRole("button", { name: "Discard" }).click();
  await expect(dialog).toHaveCount(0);
  expect(fake.calledWith("PATCH", "/questionnaire/sessions/s-1")).toHaveLength(0);
});

for (const failures of [1, 99]) {
  test(`an interview stays open when its settings request fails ${failures === 1 ? "once" : "every time"}`, async ({ page }) => {
    const fake = new QuestionnaireFake();
    await fake.install(page);
    let asked = 0;
    await page.route(/\/questionnaire\/config(\?|$)/, (route) => {
      asked += 1;
      return asked <= failures ? route.fulfill({ status: 500, json: { detail: "Internal Server Error" } }) : route.fallback();
    });
    await page.goto("/questionnaire/sessions/s-1");
    await expect(page.getByRole("button", { name: "Session options" })).toBeVisible({ timeout: 20_000 });
    await expect.poll(() => asked, { timeout: 10_000 }).toBeGreaterThan(1);
    await expect(page).toHaveURL(/\/questionnaire\/sessions\/s-1/);
  });
}
