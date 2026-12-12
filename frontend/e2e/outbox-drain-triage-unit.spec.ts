import { expect, test } from "@playwright/test";

import { outboxOutcome } from "@/components/OutboxBanner";
import { ApiError } from "@/lib/api";
import { MediaBatchError, sweepStagedObjects, uploadMediaBatch } from "@/lib/media";
import {
  acknowledgeOutboxTrouble,
  entryAlreadyCreated,
  getOutboxHealth,
  isTransient,
  isUnreachable,
  outboxIsAnswering,
  outstandingFiles,
  splitUnsendableFiles,
  syncOutbox,
  underlyingIsTransient
} from "@/lib/offline";

import { installSessionCookie, removeSessionCookie } from "./support/fakeSessionCookie";

test("the jam's mechanism has been closed at the root, and the media leg still catches", () => {
  const refusedByServer = new MediaBatchError("All 1 media file(s) failed to upload (Unsupported media type).", [
    { name: "loom.mp4", error: "Unsupported media type", cause: new ApiError(415, "Unsupported media type", null) }
  ]);
  expect(
    isTransient(refusedByServer),
    "the as-thrown reading keeps its answer: FieldInput's catch reads a false as 'discard the capture'"
  ).toBe(true);
  expect(
    underlyingIsTransient(refusedByServer),
    "and the drains' reading is classified by the 415 it wraps — this is the jam, closed"
  ).toBe(false);
  expect(isTransient(new TypeError("Failed to fetch")), "and an unrecognised failure is still 'try again'").toBe(true);
  expect(underlyingIsTransient(new TypeError("Failed to fetch")), "under both readings").toBe(true);
});

test("a 0-byte file is refused before it is sent, because afterwards it cannot be classified", () => {
  const empty = new File([], "capture-0001.jpg", { type: "image/jpeg" });
  const real = new File(["photograph bytes"], "loom.jpg", { type: "image/jpeg" });

  expect(isUnreachable(new Error('"capture-0001.jpg" is empty (0 bytes) — there is nothing to upload.'))).toBe(true);

  const split = splitUnsendableFiles([real, empty]);
  expect(split.sendable.map((file) => file.name), "the real photograph still goes").toEqual(["loom.jpg"]);
  expect(split.empty.map((file) => file.name), "and the empty one is named, not sent").toEqual(["capture-0001.jpg"]);
});

test("a batch the server only PARTLY refused keeps the files it refused", () => {
  const a = new File(["a"], "IMG_0001.jpg");
  const b = new File(["b"], "IMG_0001.jpg");
  const c = new File(["c"], "IMG_0002.jpg");
  const d = new File(["d"], "IMG_0003.jpg");
  const landed = { id: "m1" } as never;

  const outstanding = outstandingFiles([a, b, c, d], [a, b, c, d], [null, landed, null, landed]);
  expect(outstanding).toEqual([a, c]);
  expect(outstanding.length, "and the batch is NOT finished, so its index stays out of uploadedBatches").toBeGreaterThan(
    0
  );

  expect(outstandingFiles([a, b], [a, b], [landed, landed])).toEqual([]);

  const empty = new File([], "capture-0001.jpg");
  expect(outstandingFiles([a, empty], [a], [landed])).toEqual([empty]);
});

function installFakeWindow(pathname: string, storedToken: string | null): { replace: string[] } {
  const replace: string[] = [];
  const store = new Map<string, string>();
  installSessionCookie(storedToken);
  (globalThis as Record<string, unknown>).window = {
    localStorage: {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => void store.set(key, value),
      removeItem: (key: string) => void store.delete(key)
    },
    location: {
      pathname,
      protocol: "http:",
      assign: (url: string) => void replace.push(url),
      replace: (url: string) => void replace.push(url)
    }
  };
  return { replace };
}

function install401() {
  (globalThis as Record<string, unknown>).fetch = async () =>
    new Response(JSON.stringify({ detail: "Could not validate credentials" }), {
      status: 401,
      headers: { "content-type": "application/json" }
    });
}

test.afterEach(() => {
  delete (globalThis as Record<string, unknown>).window;
  removeSessionCookie();
});

const onePhotograph = () => [new File([new Uint8Array([1, 2, 3])], "loom.jpg", { type: "image/jpeg" })];

test("the media leg does not navigate either, which was the half that could not be reached", async () => {
  const recorded = installFakeWindow("/products", "stale-token-from-six-weeks-ago");
  install401();

  await expect(
    uploadMediaBatch({ files: onePhotograph(), linkedRecordType: "artisan", linkedRecordId: "a1", redirectOn401: false })
  ).rejects.toBeInstanceOf(MediaBatchError);

  expect(recorded.replace, "a background pass must leave the researcher where they are").toEqual([]);
});

test("the orphan sweeper cannot eject a researcher either — it is a five-minute timer", async () => {
  const recorded = installFakeWindow("/products", "stale-token-from-six-weeks-ago");
  install401();
  (
    (globalThis as Record<string, unknown>).window as { localStorage: { setItem(k: string, v: string): void } }
  ).localStorage.setItem("field_repo_staged_objects", JSON.stringify({ "staged/abandoned.jpg": Date.now() - 3_600_000 }));

  expect(await sweepStagedObjects(), "the stale key was reached, so the 401 really happened").toBe(1);
  expect(recorded.replace, "a timer must not take the screen away").toEqual([]);
  const journalAfter = JSON.parse(
    ((globalThis as Record<string, unknown>).window as { localStorage: { getItem(k: string): string | null } })
      .localStorage.getItem("field_repo_staged_objects") ?? "{}"
  ) as Record<string, number>;
  expect(Object.keys(journalAfter), "a dead credential must not cost us the object").toEqual([
    "staged/abandoned.jpg"
  ]);
});

test("a pass on a device with no readable store says so, and does not report an empty queue", async () => {
  const result = await syncOutbox();

  expect(result.remaining, "the count from an unreadable store is 0 and always was").toBe(0);
  expect(result.storeUnreadable, "and it now travels with the flag that disqualifies it").toBe(true);
  expect(outboxIsAnswering(getOutboxHealth()), "the health record is what the banner draws its panel from").toBe(
    false
  );
  expect(getOutboxHealth().readFailedAt, "a readonly failure is a READ failure").not.toBeNull();
  expect(getOutboxHealth().writeFailedAt, "and not a write failure — a full disk reads perfectly well").toBeNull();

  expect(outboxOutcome(result).kind).toBe("unreadable");
  expect(outboxOutcome(result).title).not.toBe("Nothing to send");

  acknowledgeOutboxTrouble();
  expect(outboxIsAnswering(getOutboxHealth())).toBe(true);
});

test("a stored createdId counts as created, so a queued create is not replayed over its own record", () => {
  expect(entryAlreadyCreated({ method: "POST", created: true, createdId: null })).toBe(true);
  expect(entryAlreadyCreated({ method: "POST", createdId: "art_9" })).toBe(true);
  expect(entryAlreadyCreated({ method: "POST" })).toBe(false);
  expect(entryAlreadyCreated({ method: "POST", createdId: "" })).toBe(false);
  expect(entryAlreadyCreated({ method: "POST", createdId: null })).toBe(false);

  expect(entryAlreadyCreated({ method: "PATCH", createdId: "art_9" })).toBe(false);
  expect(entryAlreadyCreated({ method: "PATCH", created: true })).toBe(true);
});
