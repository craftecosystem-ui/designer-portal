import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import {
  CRAFT_NAME_MAX_LENGTH,
  UNLINKED_CRAFT_GROUP,
  artisanPickerOptions,
  craftNameForArtisan,
  craftRosterCacheKey,
  craftSelectionVerdict,
  joinCraftNames,
  sortArtisansByCraft
} from "@/components/forms/recordPickers";
import {
  bodyWithRepickedReference,
  danglingCandidates,
  REFERENCE_FIELD_NOUNS,
  REFERENCE_LIST_SIBLINGS
} from "@/lib/offline";
import type { Artisan, Craft } from "@/lib/types";

const TOOL_FORM = readFileSync(join(__dirname, "..", "components", "forms", "ToolForm.tsx"), "utf8");

function codeOf(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .split(/\r?\n/)
    .filter((line) => !line.trim().startsWith("//"))
    .join("\n");
}

const CODE = codeOf(TOOL_FORM);

const craft = (id: string, name: string): Craft => ({ id, name });
const artisan = (id: string, name: string, craftId: string | null, place = "Bagru", craftName?: string): Artisan =>
  ({
    id,
    name,
    place,
    craftId,
    craft: craftName ? { id: craftId ?? "", name: craftName } : null
  }) as unknown as Artisan;

test("the craft picker refuses a selection whose joined name the wire would reject", () => {
  expect(CODE).toContain(
    "const verdict = craftSelectionVerdict({ nextCraftIds: next, currentCraftIds: craftIds, crafts: craftOptions });"
  );
  expect(CODE).toContain("setCraftLimitNotice(verdict.notice);");
  expect(CODE).toContain("if (verdict.refuse) return;");
  expect(CODE).toContain('describedBy={craftLimitNotice ? craftLimitId : undefined}');
  expect(TOOL_FORM).toContain('<p id={craftLimitId} role="alert"');

  expect(CRAFT_NAME_MAX_LENGTH).toBe(180);
  const crafts = [craft("c1", "A".repeat(120)), craft("c2", "B".repeat(120)), craft("c3", "Short")];
  const verdict = (next: string[], current: string[] = []) =>
    craftSelectionVerdict({ nextCraftIds: next, currentCraftIds: current, crafts });

  expect(verdict(["c1"])).toEqual({ refuse: false, notice: "" });
  expect(verdict(["c1", "c3"])).toEqual({ refuse: false, notice: "" });

  const refused = verdict(["c1", "c2"], ["c1"]);
  expect(refused.refuse).toBe(true);
  expect(refused.notice).toContain("242 characters");
  expect(refused.notice, "the sentence must say nothing was lost").toContain("The selection is unchanged");
  expect(refused.notice, "a count of crafts is not what was measured").not.toMatch(/Those \d+ crafts/);

  const shrinking = verdict(["c1", "c2"], ["c1", "c2", "c3"]);
  expect(shrinking.refuse, "an untick that improves an over-long selection must go through").toBe(false);
  expect(shrinking.notice).toContain("Still 242 characters");
  expect(shrinking.notice).toContain("Keep unticking");
  expect(verdict(["c1"], ["c1", "c2"])).toEqual({ refuse: false, notice: "" });
  expect(verdict(["c2", "c1"], ["c1", "c2"]).refuse).toBe(true);

  expect(verdict(["c1", "c2", "not-loaded"], ["c1"])).toEqual(refused);
});

test("one craft selection's roster cache document cannot be another's", () => {
  const cuid = (tail: string) => `clx8k2p9a${tail}`.padEnd(25, "0");
  const a = cuid("aaaa");
  const b = cuid("bbbb");
  const c = cuid("cccc");
  const d = cuid("dddd");
  const e = cuid("eeee");

  const collided = (ids: string[]) => ids.join(",").replace(/,/g, "_").slice(0, 80);
  expect(a).toHaveLength(25);
  expect(collided([a, b, c, d])).toBe(collided([a, b, c, e]));

  expect(craftRosterCacheKey([a, b, c, d].join(","))).not.toBe(craftRosterCacheKey([a, b, c, e].join(",")));

  const long = craftRosterCacheKey(Array.from({ length: 178 }, (_, i) => `c${i}`.padEnd(25, "x")).join(","));
  expect(long.length).toBeLessThan(40);
  expect(long).toMatch(/^crafts178-[0-9a-f]{16}$/);

  expect(craftRosterCacheKey(`${a},${b}`)).toBe(craftRosterCacheKey(`${a},${b}`));
  expect(craftRosterCacheKey("")).toBe("");

  for (const file of ["recordPickers.ts", "ToolAssignmentSection.tsx"]) {
    const source = readFileSync(join(__dirname, "..", "components", "forms", file), "utf8");
    expect(codeOf(source), file).toContain("filterValue: craftRosterCacheKey(craftRosterKey)");
  }
});

const CRAFTS = [craft("c-warli", "Warli"), craft("c-ajrakh", "Ajrakh"), craft("c-bandhani", "bandhani")];

test("artisans are ordered by craft name A→Z, then by artisan name A→Z", () => {
  const rows = [
    artisan("a1", "Zubeda", "c-warli"),
    artisan("a2", "Amina", "c-warli"),
    artisan("a3", "Kishan", "c-ajrakh"),
    artisan("a4", "bhavna", "c-bandhani")
  ];
  expect(sortArtisansByCraft(rows, CRAFTS).map((row) => row.name)).toEqual(["Kishan", "bhavna", "Amina", "Zubeda"]);
});

test("an artisan whose craft this form cannot name sorts LAST, never first", () => {
  const rows = [artisan("a9", "Unknown", null), artisan("a1", "Amina", "c-warli")];
  expect(sortArtisansByCraft(rows, CRAFTS).map((row) => row.id)).toEqual(["a1", "a9"]);
  expect(craftNameForArtisan(rows[0], CRAFTS)).toBe("");
});

test("the order is TOTAL, so neither client depends on its sort being stable", () => {
  const rows = [artisan("b", "Amina", "c-warli"), artisan("a", "Amina", "c-warli")];
  expect(sortArtisansByCraft(rows, CRAFTS).map((row) => row.id)).toEqual(["a", "b"]);
  expect(sortArtisansByCraft([...rows].reverse(), CRAFTS).map((row) => row.id)).toEqual(["a", "b"]);
});

test("the craft name comes from the artisan's own record first, then from the ticked crafts", () => {
  expect(craftNameForArtisan(artisan("a", "Amina", "c-warli", "Bagru", "Warli (hydrated)"), CRAFTS)).toBe("Warli (hydrated)");
  expect(craftNameForArtisan(artisan("a", "Amina", "c-warli"), CRAFTS)).toBe("Warli");
  expect(craftNameForArtisan(artisan("a", "Amina", "c-elsewhere"), CRAFTS)).toBe("");
});

test("the picker's rows carry the craft as a GROUP and the place as a searched hint", () => {
  const rows = [artisan("a2", "Amina", "c-warli"), artisan("a3", "Kishan", "c-ajrakh", "Dhamadka"), artisan("a9", "Nobody", null)];
  const options = artisanPickerOptions(rows, CRAFTS);
  expect(options.map((option) => option.group)).toEqual(["Ajrakh", "Warli", UNLINKED_CRAFT_GROUP]);
  expect(options.map((option) => option.value)).toEqual(["a3", "a2", "a9"]);
  expect(options[0]).toEqual({ value: "a3", label: "Kishan", hint: "Dhamadka", group: "Ajrakh" });
  expect(artisanPickerOptions([artisan("a", "Amina", "c-warli", "")], CRAFTS)[0].hint).toBeUndefined();
  expect(artisanPickerOptions([artisan("a", "", "c-warli")], CRAFTS)[0].label).toBe("Unnamed artisan");
});

test("the craft names are joined in TICK order, and an unnameable craft is skipped rather than printed", () => {
  expect(joinCraftNames(["c-warli", "c-ajrakh"], CRAFTS)).toBe("Warli, Ajrakh");
  expect(joinCraftNames(["c-ajrakh", "c-warli"], CRAFTS)).toBe("Ajrakh, Warli");
  expect(joinCraftNames(["c-warli", "c-nowhere"], CRAFTS)).toBe("Warli");
  expect(joinCraftNames([], CRAFTS)).toBe("");
});

const queuedTool = (extra: Record<string, unknown> = {}) =>
  JSON.stringify({
    toolkitName: "Chisel set",
    craftName: "Bandhani",
    craftId: "crf_x",
    craftIds: ["crf_x", "crf_z"],
    artisanId: "art_a",
    artisanIds: ["art_a"],
    ...extra
  });

test("re-pointing a queued tool's craft rewrites the LIST as well as the column", () => {
  const body = bodyWithRepickedReference(queuedTool(), "craftId", "crf_y");
  expect(body).not.toBeNull();
  const parsed = JSON.parse(body as string);
  expect(parsed.craftId).toBe("crf_y");
  expect(parsed.craftIds).toEqual(["crf_y", "crf_z"]);
  expect(parsed.toolkitName).toBe("Chisel set");
  expect(parsed.craftName).toBe("Bandhani");
  expect(parsed.artisanIds).toEqual(["art_a"]);
});

test('"none of them" DROPS the id from the list rather than nulling the list', () => {
  const body = bodyWithRepickedReference(queuedTool({ craftIds: ["crf_x"] }), "craftId", null);
  const parsed = JSON.parse(body as string);
  expect(parsed.craftId).toBeNull();
  expect(parsed.craftIds).toEqual([]);

  const artisan = JSON.parse(bodyWithRepickedReference(queuedTool(), "artisanId", null) as string);
  expect(artisan.artisanId).toBeNull();
  expect(artisan.artisanIds).toEqual([]);
  expect(artisan.craftIds).toEqual(["crf_x", "crf_z"]);
});

test("re-pointing at an id the list already holds does not put it in twice", () => {
  const parsed = JSON.parse(bodyWithRepickedReference(queuedTool(), "craftId", "crf_z") as string);
  expect(parsed.craftIds).toEqual(["crf_z"]);
  expect(parsed.craftId).toBe("crf_z");
});

test("a key with no plural sibling rewrites the column alone, and an unparseable body is refused", () => {
  const parsed = JSON.parse(bodyWithRepickedReference(queuedTool({ workshopId: "wsp_1" }), "workshopId", "wsp_2") as string);
  expect(parsed.workshopId).toBe("wsp_2");
  expect(parsed.craftIds).toEqual(["crf_x", "crf_z"]);
  expect(bodyWithRepickedReference("not json", "craftId", "crf_y")).toBeNull();
  expect(bodyWithRepickedReference("[1,2]", "craftId", "crf_y")).toBeNull();
  const odd = JSON.parse(bodyWithRepickedReference(queuedTool({ craftIds: [{ id: "crf_x" }] }), "craftId", "crf_y") as string);
  expect(odd.craftIds).toEqual([{ id: "crf_x" }]);
  expect(odd.craftId).toBe("crf_y");
});

test("the plural keys stay OUT of the re-pick registry, and the rewrite is what covers them", () => {
  expect(REFERENCE_FIELD_NOUNS.map(([key]) => key)).not.toContain("craftIds");
  expect(REFERENCE_FIELD_NOUNS.map(([key]) => key)).not.toContain("artisanIds");
  expect(danglingCandidates(queuedTool())).toEqual(["artisanId", "craftId"]);
  expect(Object.keys(REFERENCE_LIST_SIBLINGS).every((key) => REFERENCE_FIELD_NOUNS.some(([name]) => name === key))).toBe(
    true
  );
  const OFFLINE = codeOf(readFileSync(join(__dirname, "..", "lib", "offline.ts"), "utf8"));
  expect(OFFLINE).toContain("const body = bodyWithRepickedReference(row.body, field, chosen);");
});
