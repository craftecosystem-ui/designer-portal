import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import { MediaBatchError } from "@/lib/media";
import { isUnreachable } from "@/lib/offline";

test("a wrapped ApiError is classified by what it wraps, not by the wrapper", () => {
  expect(isUnreachable(new MediaBatchError("all 1 file(s) failed", [
    { name: "loom.mp4", error: "Unsupported media type", cause: new ApiError(415, "Unsupported media type", null) }
  ]))).toBe(false);

  expect(isUnreachable(new MediaBatchError("all 1 file(s) failed", [
    { name: "loom.jpg", error: "timeout", cause: new ApiError(408, "timeout", null) }
  ]))).toBe(true);

  expect(isUnreachable(new MediaBatchError("all 1 file(s) failed", [
    { name: "loom.jpg", error: "Failed to fetch", cause: new TypeError("Failed to fetch") }
  ]))).toBe(true);
});

test("MediaBatchError keeps every failure, not only the first", () => {
  const error = new MediaBatchError("all 2 file(s) failed", [
    { name: "a.jpg", error: "Unsupported media type", cause: new ApiError(415, "Unsupported media type", null) },
    { name: "b.jpg", error: "Payload too large", cause: new ApiError(413, "Payload too large", null) }
  ]);
  expect(error.failures).toHaveLength(2);
  expect(error.failures[1].name).toBe("b.jpg");
  expect((error as Error & { cause?: unknown }).cause).toBeInstanceOf(ApiError);
  expect(error).toBeInstanceOf(Error);
});
