import { expect, test, type Page, type Route } from "@playwright/test";

import { ListBackNavFake } from "./support/listBackNavFake";

const craft = (id: string, name: string) => ({
  id, name, slug: id, localName: null, categoryId: null, subCategoryId: null, sourceSerial: null,
  stateOfOrigin: [], stateOfPractice: [], giStatus: null, isCatchAll: false, craftCode: null
});

const EMBROIDERY = craft("c-embroidery", "Kutch Embroidery");
const WEAVING = craft("c-weaving", "Bhujodi Weaving");

const artisan = (id: string, name: string, place: string, of: typeof EMBROIDERY | null, phone: string | null = null) => ({
  id, name, place, phone, status: "APPROVED", craftId: of?.id ?? null, craft: of ? { id: of.id, name: of.name } : null,
  pehchanCardNumber: phone ? "PEH-ASHA" : null, location: phone ? { state: "Gujarat", district: "Kachchh" } : null,
  createdAt: "2026-11-07T05:00:00Z"
});

const ASHA = artisan("a-asha", "Asha Ben", "Nirona", EMBROIDERY, "9825012345");
const BINA = artisan("a-bina", "Bina Ben", "", EMBROIDERY);
const CHAND = artisan("a-chand", "Chand Bibi", "Bagru", null);
const DEV = artisan("a-dev", "Dev Lal", "Bhujodi", WEAVING);
const PEOPLE = [ASHA, BINA, CHAND, DEV];

const TOOL = {
  id: "tools-7", editAccess: "FULL", toolkitName: "Needle set", localName: null, englishName: null, craftName: "Kutch Embroidery, Bhujodi Weaving",
  artisanName: ASHA.name, place: ASHA.place, maker: "UNKNOWN", traditionType: "UNKNOWN", status: "APPROVED",
  craftId: EMBROIDERY.id, artisanId: ASHA.id, workshopId: null, designWorkshopId: null, media: [], extraMetadata: {}, completeness: null,
  craftLinks: [EMBROIDERY, WEAVING].map((c) => ({ id: `l-${c.id}`, toolId: "tools-7", craftId: c.id, craft: { id: c.id, name: c.name } })),
  artisanLinks: [{ id: "l-asha", toolId: "tools-7", artisanId: ASHA.id, artisan: ASHA }],
  createdAt: "2026-11-07T05:00:00Z", updatedAt: "2026-11-07T05:00:00Z"
};

const MATCH = {
  remoteArtisanId: "fr-asha", matchedBy: "AADHAAR", fields: { name: "Asha Ben", place: "Nirona", dateOfBirth: "1980-05-01" },
  identityFields: [], craft: null, statedAddress: null
};

async function open(page: Page, path: string) {
  await new ListBackNavFake().install(page);
  const answer = async (pathname: string, json: (url: URL) => unknown) =>
    page.route((url) => url.pathname === `/api${pathname}`, (route: Route) => route.fulfill({ json: json(new URL(route.request().url())) }));
  await answer("/crafts/catalogue", () => ({ version: "1", categories: [], crafts: [EMBROIDERY, WEAVING] }));
  await answer("/artisans", (url) => {
    const crafts = (url.searchParams.get("craftIds") ?? "").split(",").filter(Boolean);
    const items = PEOPLE.filter((person) => !crafts.length || crafts.includes(person.craftId ?? ""));
    return { items, total: items.length, page: 1, pageSize: 100, pages: 1 };
  });
  await answer("/tools/tools-7", () => TOOL);
  await answer("/cross-portal/status", () => ({ enabled: true }));
  await answer("/cross-portal/artisans/lookup", () => ({ match: MATCH }));
  await page.goto(path);
}

async function openPicker(page: Page, label: string) {
  await page
    .locator("form span.field-label", { hasText: label })
    .first()
    .locator("xpath=ancestor::*[.//*[@data-searchable-select]][1]")
    .locator("[data-searchable-select]")
    .first()
    .click();
  const panel = page.locator("[data-anchored-popover]").last();
  await expect(panel.getByRole("listbox")).toBeVisible();
  return panel;
}

const sent = (page: Page) =>
  page.evaluate(() => {
    const form = document.querySelector<HTMLInputElement>('[name="place"]')?.form;
    return Object.fromEntries([...new FormData(form ?? undefined)].filter(([, value]) => typeof value === "string")) as Record<string, string>;
  });

const carried = (page: Page) =>
  page.evaluate(() => {
    const key = Object.keys(window.localStorage).find((k) => k.startsWith("field_repo_carry_context:"));
    return key ? (JSON.parse(window.localStorage.getItem(key) as string) as Record<string, string | null>) : null;
  });

const OF_ASHA = /Asha|Nirona|9825012345|PEH-ASHA|Gujarat|Kachchh/;

const HANDOFF = new URLSearchParams({
  artisanId: ASHA.id, artisanName: ASHA.name, place: ASHA.place, craftId: EMBROIDERY.id, craftName: EMBROIDERY.name
}).toString();

for (const [form, path, name] of [
  ["product", "/products/new", "productName"],
  ["tool", "/tools/new", "toolkitName"]
] as const) {
  test(`another craft on a new ${form} takes the artisan's name and place, but nothing typed`, async ({ page }) => {
    const chooseCraft = async (next: string, gone?: string) => {
      if (form === "tool" && gone) await page.getByRole("button", { name: `Remove ${gone}`, exact: true }).click();
      const crafts = page.getByRole("combobox", { name: form === "tool" ? "Linked crafts" : "Craft", exact: true });
      await crafts.click();
      await page.locator("[data-anchored-popover]").last().getByRole("option", { name: next }).click();
      if (form === "tool") await crafts.press("Escape");
    };
    const chooseArtisan = async (person: string) => {
      const panel = await openPicker(page, "Linked artisan");
      await panel.getByRole("option", { name: person }).click();
      if (form === "tool") await panel.getByRole("button", { name: /^Confirm/ }).click();
    };
    await open(page, path);
    await chooseCraft(EMBROIDERY.name);
    await chooseArtisan(ASHA.name);
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: ASHA.name, place: ASHA.place });
    await chooseCraft(WEAVING.name, EMBROIDERY.name);
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: "", place: "" });
    expect(JSON.stringify(await sent(page))).not.toMatch(OF_ASHA);

    await chooseArtisan(DEV.name);
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: DEV.name, place: DEV.place });
    await page.locator('[name="place"]').fill("Near Bhujodi");
    await chooseCraft(EMBROIDERY.name, WEAVING.name);
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: "", place: "Near Bhujodi" });
  });

  test(`another name typed on a new ${form} undoes the link and can be taken back`, async ({ page }) => {
    const linked = async () => {
      if (form === "product") return (await sent(page)).artisanId;
      return page.locator("form span.field-label", { hasText: "Linked artisans" }).locator("xpath=..").innerText();
    };
    await open(page, `${path}?${HANDOFF}`);
    await expect(page.getByText("Continuing with")).toBeVisible();
    await expect.poll(linked).toContain(form === "product" ? ASHA.id : ASHA.name);
    await page.locator('[name="artisanName"]').fill("Nita Typed");
    await expect(page.getByText("No longer linked to Asha Ben.")).toBeVisible();
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: "Nita Typed", place: "" });
    await expect.poll(linked).not.toContain(form === "product" ? ASHA.id : ASHA.name);
    await expect(page.getByText("Continuing with")).toHaveCount(0);
    await page.getByRole("button", { name: "Link again" }).click();
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: ASHA.name, place: ASHA.place });
    await expect.poll(linked).toContain(form === "product" ? ASHA.id : ASHA.name);
    await page.locator('[name="place"]').fill("Near Nirona");
    await page.getByRole("button", { name: "Change", exact: true }).click();
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: "", place: "Near Nirona" });
    await expect(page.getByText("Location is blocked.")).toBeVisible();
    await page.locator('[name="latitude"]').fill("23.5");
    await page.locator('[name="longitude"]').fill("69.6");
    await expect(page.getByText("Location is blocked.")).toHaveCount(0);
  });

  test(`another artisan leaves nothing of the first on a new ${form}`, async ({ page }) => {
    await open(page, `${path}?${HANDOFF}`);
    await expect.poll(() => sent(page)).toMatchObject({ artisanName: ASHA.name, place: ASHA.place });
    await page.locator(`[name="${name}"]`).fill("Toran");

    const panel = await openPicker(page, "Linked artisan");
    await expect(panel.getByRole("option", { name: /Bina Ben/ })).toBeVisible();
    await expect(panel.getByRole("option", { name: /Chand Bibi|Dev Lal/ })).toHaveCount(0);
    if (form === "tool") await panel.getByRole("option", { name: /Asha Ben/ }).click();
    await panel.getByRole("option", { name: /Bina Ben/ }).click();
    if (form === "tool") await panel.getByRole("button", { name: /^Confirm/ }).click();

    await expect.poll(() => sent(page)).toMatchObject({ artisanName: BINA.name, place: "", [name]: "Toran" });
    expect(JSON.stringify(await sent(page))).not.toMatch(OF_ASHA);
    await expect(page.locator("form").filter({ has: page.locator('[name="place"]') })).not.toContainText(OF_ASHA);
    expect(await carried(page)).toMatchObject({ artisanId: BINA.id, artisanName: BINA.name, craftId: EMBROIDERY.id });
    expect(JSON.stringify(await carried(page))).not.toMatch(OF_ASHA);
  });
}

test("the next record is offered the chosen artisan's own craft, not the first one's", async ({ page }) => {
  await open(page, "/tools/tools-7/edit");
  await expect.poll(() => sent(page)).toMatchObject({ artisanName: ASHA.name });
  const panel = await openPicker(page, "Linked artisans");
  await panel.getByRole("option", { name: /Asha Ben/ }).click();
  await panel.getByRole("option", { name: /Dev Lal/ }).click();
  await expect.poll(() => sent(page)).toMatchObject({ artisanName: DEV.name, place: DEV.place });
  await expect.poll(() => carried(page)).toMatchObject({ artisanId: DEV.id, craftId: WEAVING.id, craftName: WEAVING.name });
});

test("what was typed stays when a match without it is taken over", async ({ page }) => {
  await open(page, "/artisans/new");
  await page.getByRole("textbox", { name: "Phone number" }).fill("9414012345");
  await page.locator('[name="experienceYears"]').fill("12");
  await page.getByPlaceholder("1234 5678 9012").fill("234123412346");
  await page.getByRole("button", { name: "Find", exact: true }).click();
  await page.getByRole("button", { name: "Fill the form" }).click();
  await expect.poll(() => sent(page)).toMatchObject({ name: "Asha Ben", place: "Nirona", phone: "9414012345", experienceYears: "12" });
});
