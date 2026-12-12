import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { parseListMemory } from "@/components/hooks/useListMemory";
import { artisanFields, plainWords, rows, toolFields } from "@/components/records/recordFields";
import {
  canUpdateRecord,
  RECORD_UPDATE_HREF,
  RECORD_VIEW_HREF,
  recordLoadFailure,
  recordUpdateHref,
  reviewRecordViewHref,
  rowClickIntent,
  ROW_OWN_CLICK_SELECTOR,
  type ViewableRecord
} from "@/lib/recordView";
import type { Artisan, ToolDocumentation, User, UserRole } from "@/lib/types";

const ROOT = join(__dirname, "..");
const read = (path: string) => readFileSync(join(ROOT, path), "utf8");

function account(role: UserRole): User {
  return { id: `u-${role}`, email: `${role.toLowerCase()}@example.org`, name: role, role } as User;
}

const KINDS: ViewableRecord[] = ["artisan", "product", "tool", "process", "craft", "workshop", "interview", "media"];

test.describe("where a record opens, and where Update goes", () => {
  test("every kind has a read-only page that carries the id", () => {
    for (const kind of KINDS) {
      const href = RECORD_VIEW_HREF[kind]("rec_123");
      expect(href, kind).toContain("rec_123");
      expect(href, `${kind} opens its edit form instead of its view`).not.toMatch(/\/edit\b|[?&]edit=/);
    }
  });

  test("Update keeps the id, in the shape each kind's form reads it", () => {
    expect(RECORD_UPDATE_HREF.artisan("a1")).toBe("/artisans/a1/edit");
    expect(RECORD_UPDATE_HREF.product("p1")).toBe("/products/p1/edit");
    expect(RECORD_UPDATE_HREF.tool("t1")).toBe("/tools/t1/edit");
    expect(RECORD_UPDATE_HREF.process("x1")).toBe("/processes?edit=x1");
    expect(RECORD_UPDATE_HREF.craft("c1")).toBe("/crafts?edit=c1");
    expect(RECORD_UPDATE_HREF.workshop("w1")).toBe("/workshops?edit=w1");
    expect(RECORD_UPDATE_HREF.interview("i1")).toBe("/questionnaire/sessions/i1");
    expect(recordUpdateHref("media", "m1")).toBeNull();
  });

  test("ids are encoded, so a path segment cannot be smuggled through one", () => {
    expect(RECORD_VIEW_HREF.artisan("a/b")).toBe("/artisans/a%2Fb");
    expect(RECORD_UPDATE_HREF.craft("a&new=1")).toBe("/crafts?edit=a%26new%3D1");
  });
});

test.describe("Update is drawn only for a reader whose save would land", () => {
  test("signed out sees no Update anywhere", () => {
    for (const kind of KINDS) expect(canUpdateRecord(null, kind), kind).toBe(false);
  });

  test("a file never offers Update, whatever the role", () => {
    expect(canUpdateRecord(account("MASTER_ADMIN"), "media")).toBe(false);
  });

  test("crafts and workshops follow require_craft_manager / require_workshop_manager — Professor and above", () => {
    for (const kind of ["craft", "workshop"] as const) {
      expect(canUpdateRecord(account("RESEARCHER"), kind), kind).toBe(false);
      expect(canUpdateRecord(account("DESIGNER"), kind), kind).toBe(false);
      expect(canUpdateRecord(account("PROFESSOR"), kind), kind).toBe(true);
      expect(canUpdateRecord(account("ADMIN"), kind), kind).toBe(true);
    }
  });

  test("the field records and interviews keep their PATCH gate of a plain sign-in", () => {
    for (const kind of ["artisan", "product", "tool", "process", "interview"] as const) {
      expect(canUpdateRecord(account("CROWDSOURCE_VOLUNTEER"), kind), kind).toBe(true);
    }
  });
});

test.describe("a press on a row", () => {
  const base = { button: 0, insideRow: true, onOwnControl: false };

  test("opens the record on a plain primary click", () => {
    expect(rowClickIntent(base)).toBe("open");
  });

  test("belongs to the control it landed on", () => {
    expect(rowClickIntent({ ...base, onOwnControl: true })).toBe("ignore");
  });

  test("is ignored when it started outside the row — a portalled menu raised from it", () => {
    expect(rowClickIntent({ ...base, insideRow: false })).toBe("ignore");
  });

  test("is ignored when the reader was selecting text to copy", () => {
    expect(rowClickIntent({ ...base, selectedText: "Bagru" })).toBe("ignore");
    expect(rowClickIntent({ ...base, selectedText: "   " })).toBe("open");
  });

  test("asks for a new tab on a middle click or a modified click, as the real link does", () => {
    expect(rowClickIntent({ ...base, button: 1 })).toBe("open-new-tab");
    expect(rowClickIntent({ ...base, ctrlKey: true })).toBe("open-new-tab");
    expect(rowClickIntent({ ...base, metaKey: true })).toBe("open-new-tab");
    expect(rowClickIntent({ ...base, shiftKey: true })).toBe("open-new-tab");
    expect(rowClickIntent({ ...base, button: 2 })).toBe("ignore");
  });

  test("the own-control selector covers every control a row carries", () => {
    for (const selector of ["a[href]", "button", "input", "select", "textarea", "label", "summary", "audio", "video", "[role='button']", "[data-row-ignore]"]) {
      expect(ROW_OWN_CLICK_SELECTOR, selector).toContain(selector);
    }
  });
});

test.describe("the read-only page prints what the list prints, and no more", () => {
  const artisan = {
    id: "a1",
    name: "Kamla Devi",
    place: "Bagru",
    status: "APPROVED",
    aadhaarNumber: "234123412346",
    pehchanCardAvailable: true,
    pehchanCardNumber: "RJ-1234-5678",
    notes: "  ",
    createdAt: "2026-10-01T10:00:00.000Z"
  } as Artisan;

  test("never the Aadhaar or Pehchan digits — only that a card is on file", () => {
    const printed = artisanFields(artisan);
    const all = printed.map((row) => row.value).join(" | ");
    expect(all).not.toContain("234123412346");
    expect(all).not.toContain("2346");
    expect(all).not.toContain("RJ-1234-5678");
    expect(printed.find((row) => row.label === "Aadhaar number")?.value).toBe("On file");
    expect(printed.find((row) => row.label === "Pehchan card number")?.value).toBe("On file");
  });

  test("empty values are left out rather than printed as a dash", () => {
    const printed = artisanFields(artisan);
    expect(printed.map((row) => row.label)).not.toContain("Notes");
    expect(rows([["A", ""], ["B", null], ["C", undefined], ["D", false], ["E", 0]])).toEqual([
      { label: "D", value: "No" },
      { label: "E", value: "0" }
    ]);
  });

  test("stored codes read as words; Decimal strings read as numbers with their unit", () => {
    expect(plainWords("HIGH_DEMAND")).toBe("High demand");
    expect(plainWords("Hand forged")).toBe("Hand forged");
    const tool = { id: "t1", toolkitName: "Chhapa", lengthInches: "12.50", weight: "abc", maker: "SELF_MADE" } as unknown as ToolDocumentation;
    const printed = toolFields(tool);
    expect(printed.find((row) => row.label === "Length")?.value).toBe("12.5 in");
    expect(printed.map((row) => row.label)).not.toContain("Weight");
    expect(printed.find((row) => row.label === "Maker")?.value).toBe("Self made");
  });
});

test.describe("Back lands where the reader left the list", () => {
  test("a stored place is read back only in the shape it was written", () => {
    expect(parseListMemory(null)).toBeNull();
    expect(parseListMemory("not json")).toBeNull();
    expect(parseListMemory("[1,2]")).toBeNull();
    expect(
      parseListMemory(
        JSON.stringify({
          query: "bagru",
          applied: "bagru",
          page: 4,
          scrollY: 820,
          funnel: { workshopId: "w1", craftId: "", artisanId: "" }
        })
      )
    ).toEqual({ query: "bagru", applied: "bagru", page: 4, scrollY: 820, funnel: { workshopId: "w1", craftId: "", artisanId: "" } });
    expect(parseListMemory(JSON.stringify({ page: 0, scrollY: -5, funnel: { workshopId: "w1" } }))).toEqual({});
    expect(parseListMemory(JSON.stringify({ page: 2.5 }))).toEqual({});
    expect(parseListMemory(JSON.stringify({ filters: { status: "SUBMITTED", kind: 3, on: "1" } }))).toEqual({
      filters: { status: "SUBMITTED", on: "1" }
    });
  });
});

test.describe("every record list opens its rows read-only", () => {
  const LISTS: Array<[path: string, kind: ViewableRecord]> = [
    ["app/(protected)/artisans/page.tsx", "artisan"],
    ["app/(protected)/products/page.tsx", "product"],
    ["app/(protected)/tools/page.tsx", "tool"],
    ["app/(protected)/processes/page.tsx", "process"],
    ["app/(protected)/crafts/page.tsx", "craft"],
    ["app/(protected)/workshops/page.tsx", "workshop"],
    ["app/(protected)/media/page.tsx", "media"]
  ];

  for (const [path, kind] of LISTS) {
    test(`${path} — the whole row opens the ${kind}, and its action says Update`, () => {
      const source = read(path);
      expect(source).toContain(`<OpenableRow`);
      expect(source).toContain(`RECORD_VIEW_HREF.${kind}(`);
      expect(source, "the row's name must be the keyboard route — a real link").toContain("<OpenableRowLink");
      expect(source).not.toMatch(/className=\{rowAction\("edit"\)\}[^>]*>\s*Edit\s*</);
      expect(source).not.toMatch(/>\s*Edit\s*<\/(Link|button)>/);
    });
  }

  test("the review queue opens the record it is reviewing, read-only, from anywhere on the row", () => {
    const review = read("app/(protected)/review/page.tsx");
    expect(review).toContain("<OpenableRow");
    expect(review).toContain("reviewRecordViewHref(item.recordType, item.id)");
    expect(review).toContain("<OpenableRowLink");
    expect(reviewRecordViewHref("questionnaire", "q1")).toBe("/questionnaire/sessions/q1/view");
    expect(reviewRecordViewHref("artisan", "a1")).toBe("/artisans/a1");
    expect(reviewRecordViewHref("somethingElse", "x")).toBeNull();
  });

  test("the folder browser's file cards open the stored file's page", () => {
    const data = read("app/(protected)/data/page.tsx");
    expect(data).toContain("fileHref: (mediaId) => RECORD_VIEW_HREF.media(mediaId)");
    const rows = read("components/dataExplorer/FolderContents.tsx");
    expect(rows).toContain("const href = file.mediaId ? fileHref(file.mediaId) : null;");
    expect(rows).toContain("onClick={(event) => openRow(event, href, file)}");
  });
});

test("a record that did not open says gone or not yours, never the server's bare words", () => {
  expect(recordLoadFailure("artisan", 404, "Record not found")).toBe("This artisan could not be found. It may have been deleted.");
  expect(recordLoadFailure("artisan", 403, "Forbidden")).toBe("Your account can't open this artisan.");
  expect(recordLoadFailure("artisan", 404, null)).not.toMatch(/shared|access|permission/i);
  expect(recordLoadFailure("artisan", 500, "The server couldn't respond.")).toBe("The server couldn't respond.");
  expect(recordLoadFailure("artisan", null, "Record not found")).toBe("Unable to load this artisan.");
  expect(recordLoadFailure("artisan", null, "")).toBe("Unable to load this artisan.");
});
