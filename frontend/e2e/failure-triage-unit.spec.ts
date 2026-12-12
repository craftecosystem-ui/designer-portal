import { expect, test } from "@playwright/test";

import { ApiError, ApiUnconfiguredError } from "@/lib/api";
import {
  ANDROID_DIVERGENCE,
  FAILURE_TRIAGE,
  LocalRefusalError,
  StorageError,
  isCredentialExpiry,
  isSchemaRefusal,
  isTransient,
  isUnreachable,
  triageAsThrown,
  triageFailure,
  underlyingIsTransient,
  type FailureKind
} from "@/lib/failureTriage";
import { MediaBatchError } from "@/lib/media";

const EXTRA_FORBIDDEN = {
  detail: [{ type: "extra_forbidden", loc: ["body", "merge"], msg: "Extra inputs are not permitted" }]
};

function asBatchFailure(error: unknown, name = "loom.jpg"): MediaBatchError {
  return new MediaBatchError(`All 1 media file(s) failed to upload (${name}).`, [
    { name, error: error instanceof Error ? error.message : String(error), cause: error }
  ]);
}

const MATRIX: Array<{ what: string; error: () => unknown; kind: FailureKind }> = [
  { what: "a dropped connection", error: () => new TypeError("Failed to fetch"), kind: "unreachable" },
  { what: "an aborted request", error: () => Object.assign(new Error("The operation was aborted."), { name: "AbortError" }), kind: "unreachable" },
  { what: "a thrown non-error", error: () => "not an error at all", kind: "unreachable" },
  { what: "a bare Error with nothing on it", error: () => new Error("something went wrong"), kind: "unreachable" },
  { what: "408, a proxy saying the request never completed", error: () => new ApiError(408, "timeout", null), kind: "unreachable" },

  { what: "500, the server reached and broken", error: () => new ApiError(500, "boom", null), kind: "transient" },
  { what: "502 behind a load balancer", error: () => new ApiError(502, "bad gateway", null), kind: "transient" },
  { what: "503 in a deploy window", error: () => new ApiError(503, "unavailable", null), kind: "transient" },
  { what: "504 from a slow upstream", error: () => new ApiError(504, "gateway timeout", null), kind: "transient" },
  { what: "429, the server asking for time", error: () => new ApiError(429, "slow down", null), kind: "transient" },

  { what: "401 on an expired token", error: () => new ApiError(401, "Could not validate credentials", null), kind: "credential-expired" },

  { what: "422 naming a key the server does not know", error: () => new ApiError(422, "merge: Extra inputs are not permitted", EXTRA_FORBIDDEN), kind: "schema-drift" },

  { what: "400 on a malformed request", error: () => new ApiError(400, "bad request", null), kind: "refused" },
  { what: "403 on a permission", error: () => new ApiError(403, "Not permitted", null), kind: "refused" },
  { what: "404 on a record that is gone", error: () => new ApiError(404, "Record not found", null), kind: "refused" },
  { what: "409 on a clash", error: () => new ApiError(409, "That Aadhaar is already registered", null), kind: "refused" },
  { what: "413 on a file over the limit", error: () => new ApiError(413, "Payload too large", null), kind: "refused" },
  { what: "415 on a container the server will not take", error: () => new ApiError(415, "Unsupported media type", null), kind: "refused" },
  { what: "422 on a field a validator rejected", error: () => new ApiError(422, "amount: not a valid number", { detail: [{ type: "decimal_parsing", loc: ["body", "amount"], msg: "…" }] }), kind: "refused" },

  { what: "a 0-byte file", error: () => new LocalRefusalError('"capture-0001.jpg" is empty (0 bytes) — there is nothing to upload.'), kind: "permanent" },

  { what: "a bucket refusing the signature (S3 403)", error: () => new StorageError("Object storage upload failed: HTTP 403", 403), kind: "refused" },
  { what: "an object over the bucket's size limit (S3 413)", error: () => new StorageError("Object storage upload failed: HTTP 413", 413), kind: "refused" },
  { what: "object storage in a deploy window (S3 503)", error: () => new StorageError("Object storage upload failed: HTTP 503", 503), kind: "transient" },
  { what: "object storage asking for time (S3 429)", error: () => new StorageError("Object storage upload failed: HTTP 429", 429), kind: "transient" },
  { what: "a transfer that stalled with no answer", error: () => new StorageError("Object storage upload stalled — no data moved for 90s"), kind: "unreachable" }
];

test("every failure sorts to exactly one row of the table, bare", () => {
  for (const row of MATRIX) {
    expect(triageFailure(row.error()).kind, row.what).toBe(row.kind);
  }
});

test("and to the SAME row when it arrives wrapped, which is how both drains meet it", () => {
  for (const row of MATRIX) {
    expect(triageFailure(asBatchFailure(row.error())).kind, `${row.what}, wrapped`).toBe(row.kind);
  }
});

test("each predicate is exactly its row of the table and nothing else", () => {
  for (const row of MATRIX) {
    for (const shape of [row.error(), asBatchFailure(row.error())]) {
      const opened = triageFailure(shape);
      const asThrown = triageAsThrown(shape);
      expect(isUnreachable(shape), `${row.what}: isUnreachable`).toBe(opened.kind === "unreachable");
      expect(isCredentialExpiry(shape), `${row.what}: isCredentialExpiry`).toBe(opened.kind === "credential-expired");
      expect(isSchemaRefusal(shape), `${row.what}: isSchemaRefusal`).toBe(opened.kind === "schema-drift");
      expect(underlyingIsTransient(shape), `${row.what}: underlyingIsTransient`).toBe(
        opened.retry === "connection" || opened.retry === "later"
      );
      expect(isTransient(shape), `${row.what}: isTransient`).toBe(
        asThrown.retry === "connection" || asThrown.retry === "later"
      );
    }
  }
});

test("nothing a drain marks against an item is also something it retries by itself", () => {
  for (const row of Object.values(FAILURE_TRIAGE)) {
    const marksTheItem = row.drain === "record-against-the-item" || row.drain === "record-but-retry-next-run";
    const worthRetryingNow = row.retry === "connection" || row.retry === "later";
    if (worthRetryingNow) {
      expect(marksTheItem, `${row.kind}: a drain that retries an item must not also mark it refused`).toBe(false);
    }
    if (marksTheItem) {
      expect(worthRetryingNow, `${row.kind}: a drain that marks an item must not also retry it`).toBe(false);
    }
  }
});

test("a 0-byte file has a type now, and it is not 'the connection is at fault'", () => {
  const empty = new LocalRefusalError('"capture-0001.jpg" is empty (0 bytes) — there is nothing to upload.');
  expect(triageFailure(empty).kind).toBe("permanent");
  expect(isUnreachable(empty), "no connection can change it").toBe(false);
  expect(isTransient(empty), "and retrying it for ever is the jam").toBe(false);
  expect(triageFailure(asBatchFailure(empty)).kind, "wrapped, which is how a drain meets it").toBe("permanent");

  expect(isUnreachable(new Error('"capture-0001.jpg" is empty (0 bytes) — there is nothing to upload.'))).toBe(true);
});

test("a site published with no API address keeps its queued work and still tells the person", () => {
  const unconfigured = new ApiUnconfiguredError();
  expect(triageFailure(unconfigured).kind).toBe("transient");
  expect(isTransient(unconfigured), "the work is kept").toBe(true);
  expect(isUnreachable(unconfigured), "but it is not the visitor's signal, and must not be reported as one").toBe(false);
});

test("the web does NOT fold 401 into isTransient, and the divergence is recorded as intentional", () => {
  const expired = new ApiError(401, "Could not validate credentials", null);
  expect(isTransient(expired), "the web keeps 401 out of isTransient").toBe(false);
  expect(isCredentialExpiry(expired), "and asks the question separately").toBe(true);
  expect(isUnreachable(expired), "a 401 is an answer, so it is not offline either").toBe(false);
  expect(isCredentialExpiry(asBatchFailure(expired))).toBe(true);

  expect(ANDROID_DIVERGENCE.status).toBe(401);
  expect(ANDROID_DIVERGENCE.web).toBe("credential-expired");
  expect(FAILURE_TRIAGE["credential-expired"].drain).toBe("stop-and-ask-for-sign-in");
});
