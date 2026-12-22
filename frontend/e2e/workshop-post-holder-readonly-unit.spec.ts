import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { readHeldWorkshopPosts } from "@/app/(protected)/officers/oversight";
import {
  HELD_POST_PENDING,
  MEDIA_HELD_REASON,
  heldPostReason,
  mediaHeldReason,
  mediaUploadHold,
  mediaWorkshopIds,
  mediaWriteHold,
  recordFilingHold,
  reviewEditHold,
  reviewRecordWorkshopIds,
  writesHeld
} from "@/components/designworkshop/HeldPostNotice";
import type { User, UserRole } from "@/lib/types";

import { installSessionCookie } from "./support/fakeSessionCookie";

const FRONTEND = join(__dirname, "..");
const read = (...parts: string[]) => readFileSync(join(FRONTEND, ...parts), "utf8");
const readBackend = (...parts: string[]) => readFileSync(join(FRONTEND, "..", "backend", ...parts), "utf8");

const realFetch = globalThis.fetch;

const account = (role: UserRole, id = `u-${role.toLowerCase()}`): User =>
  ({ id, email: `${id}@example.org`, name: role, role }) as User;

function installFakeWindow() {
  installSessionCookie("a-perfectly-good-token");
  (globalThis as Record<string, unknown>).window = {
    location: { pathname: "/design-workshops/w1", protocol: "http:", assign: () => undefined, replace: () => undefined }
  };
}

function serveStaffing(answers: { oversight: unknown; inspectors: unknown } | "fail") {
  const asked: string[] = [];
  (globalThis as Record<string, unknown>).fetch = async (input: RequestInfo | URL) => {
    const url = String(input);
    asked.push(url);
    if (answers === "fail") {
      return new Response(JSON.stringify({ detail: "Something broke" }), {
        status: 500,
        headers: { "content-type": "application/json" }
      });
    }
    const body = url.includes("/design-workshop-inspections/")
      ? { workshopId: "w1", inspectors: answers.inspectors }
      : { workshopId: "w1", title: "Loom", status: "IN_PROGRESS", designerName: null, designers: [], oversight: answers.oversight };
    return new Response(JSON.stringify(body), { status: 200, headers: { "content-type": "application/json" } });
  };
  return asked;
}

test.afterEach(() => {
  delete (globalThis as Record<string, unknown>).window;
  (globalThis as Record<string, unknown>).fetch = realFetch;
});

test("an account that may not appoint is never asked, and costs no request", async () => {
  installFakeWindow();
  const asked = serveStaffing({ oversight: [], inspectors: [] });
  expect(await readHeldWorkshopPosts("w1", account("DESIGNER"))).toEqual([]);
  expect(await readHeldWorkshopPosts("w1", null)).toEqual([]);
  expect(asked, "nothing was asked").toEqual([]);
});

test("an appointer's posts are read off the oversight rows and the inspection rows, in the server's order", async () => {
  installFakeWindow();
  const reader = account("ADMIN");
  const asked = serveStaffing({
    oversight: [
      { capacity: "REGIONAL_DIRECTOR", userId: reader.id },
      { capacity: "ASSISTANT_DIRECTOR", userId: "u-somebody-else" }
    ],
    inspectors: [{ userId: reader.id }]
  });
  expect(await readHeldWorkshopPosts("w1", reader)).toEqual(["REGIONAL_DIRECTOR", "INSPECTION"]);
  expect(asked.some((url) => url.includes("/design-workshop-oversight/w1")), "the oversight read").toBe(true);
  expect(asked.some((url) => url.includes("/design-workshop-inspections/w1/inspectors")), "the inspection read").toBe(true);
});

test("a failed read answers none known — never a claim that no post is held", async () => {
  installFakeWindow();
  serveStaffing("fail");
  expect(await readHeldWorkshopPosts("w1", account("ADMIN"))).toEqual([]);
});

test("three states: still asking holds the writes, none known releases them, and only an appointer is ever asked", () => {
  expect(writesHeld(undefined), "still asking").toBe(true);
  expect(writesHeld("You are this workshop's inspector, …"), "a post held").toBe(true);
  expect(writesHeld(null), "none known").toBe(false);

  expect(heldPostReason(undefined)).toBe(HELD_POST_PENDING);
  expect(heldPostReason(null)).toBeNull();
  expect(heldPostReason("the refusal")).toBe("the refusal");
});

const REFUSAL = "You are this workshop's inspector, so you can read it but not change it.";

test("a stored workshop holds the record — Save, Delete and the picker; a chosen one holds Save and leaves the picker live", () => {
  const stored = recordFilingHold(REFUSAL, null, "artisan");
  expect(stored.recordHeld).toBe(true);
  expect(stored.saveHeld).toBe(true);
  expect(stored.notice).toBe(
    `This artisan belongs to a workshop you oversee, so it can't be changed or deleted. ${REFUSAL}`
  );

  const chosen = recordFilingHold(null, REFUSAL, "product");
  expect(chosen.recordHeld, "the picker stays live: choosing another workshop is the way out").toBe(false);
  expect(chosen.saveHeld).toBe(true);
  expect(chosen.notice).toBe(
    `You oversee that workshop, so this product can't be filed there — choose another. ${REFUSAL}`
  );

  expect(recordFilingHold(undefined, null, "tool")).toEqual({
    recordHeld: true,
    saveHeld: true,
    notice: undefined,
    stored: undefined
  });
  expect(recordFilingHold(null, undefined, "tool")).toEqual({ recordHeld: false, saveHeld: true, notice: undefined, stored: null });
  expect(recordFilingHold(REFUSAL, REFUSAL, "process").notice).toMatch(/^This process belongs to a workshop you oversee/);
  expect(recordFilingHold(null, null, "interview")).toEqual({ recordHeld: false, saveHeld: false, notice: null, stored: null });

  expect(stored.stored).toBe(REFUSAL);
  expect(chosen.stored, "a chosen workshop holds no file that is already attached").toBeNull();
});

test("a file's own columns name its workshops — the filing and the stage tag, compared as the server does", () => {
  expect(readBackend("app", "services", "dictation_consent.py")).toContain('MEDIA_TAG = "designWorkshop"');
  expect(mediaWorkshopIds({ designWorkshopId: "w1" })).toEqual(["w1"]);
  expect(mediaWorkshopIds({ linkedRecordType: "designWorkshop", linkedRecordId: "w2" })).toEqual(["w2"]);
  expect(mediaWorkshopIds({ linkedRecordType: " DESIGNWORKSHOP ", linkedRecordId: " w2 " })).toEqual(["w2"]);
  expect(mediaWorkshopIds({ designWorkshopId: "w1", linkedRecordType: "designWorkshop", linkedRecordId: "w2" })).toEqual([
    "w1",
    "w2"
  ]);
  expect(mediaWorkshopIds({ designWorkshopId: "w1", linkedRecordType: "designWorkshop", linkedRecordId: "w1" }), "asked once").toEqual([
    "w1"
  ]);
  expect(mediaWorkshopIds({ linkedRecordType: "artisan", linkedRecordId: "a1" })).toEqual([]);
  expect(mediaWorkshopIds({ designWorkshopId: null, linkedRecordType: null, linkedRecordId: null })).toEqual([]);
});

test("one file's hold is the server's rule in three states: refused if any workshop is held", () => {
  expect(mediaWriteHold([]), "a file that names no workshop").toBeNull();
  expect(mediaWriteHold([null, null])).toBeNull();
  expect(mediaWriteHold([null, undefined]), "still asking about one of them").toBeUndefined();
  expect(mediaWriteHold([undefined, REFUSAL]), "a held post is known, whatever is still out").toBe(REFUSAL);
  expect(mediaWriteHold([REFUSAL, null])).toBe(REFUSAL);

  expect(mediaHeldReason(REFUSAL)).toBe(MEDIA_HELD_REASON);
  expect(mediaHeldReason(undefined)).toBe(HELD_POST_PENDING);
  expect(mediaHeldReason(null)).toBeNull();
});

const MEDIA_SCREENS: ReadonlyArray<{ screen: string; path: string[]; must: string[]; mustNot?: string[] }> = [
  {
    screen: "Miscellaneous Media — Delete and Transcribe now on each row",
    path: ["app", "(protected)", "media", "page.tsx"],
    must: [
      "const heldFor = useHeldPostRefusals([",
      "...(data?.items ?? []).filter(writable).flatMap(mediaWorkshopIds),",
      "const holdOf = (item: MediaFile): HeldPostRefusal => (writable(item) ? heldFor(mediaWorkshopIds(item)) : null);",
      "disabled={transcribingId === item.id || writesHeld(hold)}",
      "onClick={() => remove(item)}",
      "disabled={writesHeld(hold)}",
      "aria-describedby={typeof hold === \"string\" ? heldNoticeId : undefined}",
      'refusal={mediaListNotice((data?.items ?? []).map(holdOf), "deleted or re-transcribed")}',
      "{MEDIA_HELD_LABEL}",
      'setError(err instanceof Error ? err.message : "Unable to remove media file");',
      'setError(err instanceof Error ? err.message : "Unable to transcribe this file right now");'
    ],
    mustNot: ["onClick={() => remove(item.id)}"]
  },
  {
    screen: "a record's attached files — the ✕ and the re-run transcript on each",
    path: ["components", "media", "ExistingMedia.tsx"],
    must: [
      "recordHold: HeldPostRefusal;",
      "const holdOf = (media: MediaFile): HeldPostRefusal => mediaWriteHold([recordHold, heldFor(mediaWorkshopIds(media))]);",
      "if (writesHeld(holdOf(media))) return;",
      "removeHeld={writesHeld(hold)}",
      "statusLabel={typeof hold === \"string\" ? MEDIA_HELD_LABEL : null}",
      "readOnlyReason={mediaHeldReason(hold)}",
      'refusal={mediaListNotice(shown.map(holdOf), "removed or re-transcribed")}',
      'setError(err instanceof ApiError ? err.message : "Unable to remove this media file.");'
    ],
    mustNot: ["recordHold = null", "recordHold?:"]
  },
  {
    screen: "the transcript's re-run control",
    path: ["components", "media", "TranscriptBlock.tsx"],
    must: [
      "disabled={running || Boolean(readOnlyReason)}",
      "if (readOnlyReason) return;",
      'setFailure(err instanceof Error ? err.message : "Transcribing now failed.'
    ]
  },
  {
    screen: "the tile's remove control",
    path: ["components", "media", "MediaLightbox.tsx"],
    must: ["disabled={removeHeld}", "if (!removeHeld) onRemove();", "aria-describedby={removeHeld ? removeDescribedBy : undefined}"]
  },
  {
    screen: "a process's and its steps' attached files",
    path: ["components", "forms", "ProcessForm.tsx"],
    must: [
      "recordHold: HeldPostRefusal;",
      "if (writesHeld(holdOf(media))) return;",
      "removeHeld={writesHeld(hold)}",
      'onError(err instanceof Error ? err.message : "Unable to remove media");'
    ]
  },
  {
    screen: "the recovered recordings — the relink control",
    path: ["app", "(protected)", "admin", "page.tsx"],
    must: [
      "const heldFor = useHeldPostRefusals((orphans ?? []).flatMap(mediaWorkshopIds));",
      "const hold = heldFor(mediaWorkshopIds(item));",
      "{writesHeld(hold) ? (",
      "{MEDIA_HELD_LABEL}",
      '"relinked")}'
    ]
  },
  {
    screen: "the identity photograph's keep and delete, under the stage form's own lock",
    path: ["components", "designworkshop", "IdentityCardReader.tsx"],
    must: [
      'onClick={() => void decide(entry.mediaId, "DISCARD")}',
      'onClick={() => void decide(entry.mediaId, "STORE")}',
      "the photo is still stored. ${error.message}`"
    ]
  }
];

for (const { screen, path, must, mustNot } of MEDIA_SCREENS) {
  test(`a post holder's file writes are held, with the reason, on ${screen}`, () => {
    const source = read(...path);
    for (const line of must) {
      expect(source, `${path.join("/")} has lost: ${line}`).toContain(line);
    }
    for (const line of mustNot ?? []) {
      expect(source, `${path.join("/")} still has: ${line}`).not.toContain(line);
    }
  });
}

function webSources(dir: string, found: string[] = []): string[] {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) webSources(full, found);
    else if ((entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) && !entry.name.endsWith(".generated.ts")) found.push(full);
  }
  return found;
}

test("every web call that changes a stored file comes from one of the held screens above", () => {
  const found = { deletes: [] as string[], reruns: [] as string[], identity: [] as string[], relinks: [] as string[] };
  for (const tree of ["app", "components", "lib"]) {
    for (const file of webSources(join(FRONTEND, tree))) {
      const source = readFileSync(file, "utf8");
      const where = file.slice(FRONTEND.length + 1).replace(/\\/g, "/");
      if (/apiFetch\(`\/media\/\$\{[^}]+\}`,\s*\{\s*method:\s*"DELETE"/.test(source)) found.deletes.push(where);
      if (/transcribeMediaNow\(/.test(source) && where !== "lib/media.ts") found.reruns.push(where);
      if (/decideIdentityPhotograph\(/.test(source) && where !== "lib/identityPhotoRetention.ts") found.identity.push(where);
      if (/\/relink[`"']/.test(source)) found.relinks.push(where);
    }
  }
  expect(found.deletes.sort()).toEqual(
    ["app/(protected)/media/page.tsx", "components/forms/ProcessForm.tsx", "components/media/ExistingMedia.tsx"].sort()
  );
  expect(found.reruns.sort()).toEqual(["app/(protected)/media/page.tsx", "components/media/TranscriptBlock.tsx"].sort());
  expect(found.identity).toEqual(["components/designworkshop/IdentityCardReader.tsx"]);
  expect(found.relinks).toEqual([]);
});

test("the /media upload is held on the workshop chosen and on what the files hang off — the choice first", () => {
  expect(mediaUploadHold(null, null), "nothing held, nothing said").toBeNull();
  expect(mediaUploadHold(undefined, null), "still asking about the workshop chosen").toBeUndefined();
  expect(mediaUploadHold(null, undefined), "still asking about the linked record's").toBeUndefined();
  const chosen = mediaUploadHold(REFUSAL, null);
  expect(chosen).toBe(
    `You oversee that workshop, so these files can't be filed under it — choose another, or none. ${REFUSAL}`
  );
  expect(mediaUploadHold(null, REFUSAL)).toBe(
    `That record belongs to a workshop you oversee, so these files can't be attached to it — choose another. ${REFUSAL}`
  );
  expect(mediaUploadHold(REFUSAL, undefined)).toBe(chosen);
  expect(mediaUploadHold(undefined, REFUSAL)).toMatch(/^That record belongs to a workshop you oversee/);
  expect(mediaUploadHold(REFUSAL, REFUSAL)).toBe(chosen);
});

test("the review queue's edit is held on the workshop its record or file names, and keeps the three decisions", () => {
  expect(reviewRecordWorkshopIds("artisan", { designWorkshopId: "w1" })).toEqual(["w1"]);
  expect(reviewRecordWorkshopIds("questionnaire", { designWorkshopId: " w2 " })).toEqual(["w2"]);
  expect(reviewRecordWorkshopIds("product", { designWorkshopId: null })).toEqual([]);
  expect(reviewRecordWorkshopIds("workshop", { title: "Bagru" }), "a crafts workshop names none").toEqual([]);
  expect(reviewRecordWorkshopIds("artisan", null)).toEqual([]);
  expect(
    reviewRecordWorkshopIds("media", { designWorkshopId: "w1", linkedRecordType: "designWorkshop", linkedRecordId: "w2" })
  ).toEqual(["w1", "w2"]);
  expect(reviewRecordWorkshopIds("media", { linkedRecordType: "artisan", linkedRecordId: "a1" })).toEqual([]);

  expect(reviewEditHold(null, "artisan")).toBeNull();
  expect(reviewEditHold(undefined, "artisan"), "still asking").toBeUndefined();
  expect(reviewEditHold(REFUSAL, "artisan")).toBe(
    `This artisan belongs to a workshop you oversee, so its fields can't be edited — you can still approve, reject or send it back. ${REFUSAL}`
  );
  expect(reviewEditHold(REFUSAL, "questionnaire")).toMatch(/^This interview belongs to a workshop you oversee/);
  expect(reviewEditHold(REFUSAL, "media")).toMatch(/^This file belongs to a workshop you oversee, so its fields/);
});
