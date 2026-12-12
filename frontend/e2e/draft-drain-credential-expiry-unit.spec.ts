import { expect, test } from "@playwright/test";

import { ApiError, PASSWORD_CHANGE_REQUIRED_HEADER } from "@/lib/api";
import { stageRefusalIsPassLevel } from "@/lib/designWorkshopStore";
import { MediaBatchError } from "@/lib/media";

const expired = () => new ApiError(401, "Could not validate credentials", null);

const gated = () =>
  new ApiError(401, "Choose a new password to continue.", null, new Headers({ [PASSWORD_CHANGE_REQUIRED_HEADER]: "1" }));

function asBatchFailure(error: unknown, name = "loom.jpg"): MediaBatchError {
  return new MediaBatchError(`All 1 media file(s) failed to upload (${name}).`, [
    { name, error: error instanceof Error ? error.message : String(error), cause: error }
  ]);
}

test("a plain 401 on a stage is handed to the pass, never recorded against the stage", () => {
  expect(stageRefusalIsPassLevel(expired())).toBe(true);
  expect(stageRefusalIsPassLevel(asBatchFailure(expired()))).toBe(true);
  expect(stageRefusalIsPassLevel(gated())).toBe(true);
});
