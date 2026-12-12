import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import {
  acknowledgedIds,
  mergedSurvivorId,
  possibleDuplicateHold,
  type DuplicateCandidate
} from "@/lib/duplicates";

function candidate(id: string, score: number, extra: Partial<DuplicateCandidate["artisan"]> = {}): DuplicateCandidate {
  return {
    artisan: { id, name: `Artisan ${id}`, place: "Bagru", craft: "Dabu", birthYear: 1971, ...extra },
    score,
    band: score >= 0.9 ? "VERY_LIKELY" : score >= 0.75 ? "LIKELY" : "POSSIBLE",
    reasons: [{ code: "NAME", label: "Names 92% alike" }]
  };
}

test("a create always sends a list: [] when nothing was set aside, never more than 20", () => {
  expect(acknowledgedIds(new Set())).toEqual([]);
  expect(acknowledgedIds(new Set(["x", "y"]))).toEqual(["x", "y"]);
  expect(acknowledgedIds(new Set(Array.from({ length: 30 }, (_, i) => `id${i}`)))).toHaveLength(20);
});

test("the hold and the merged redirect are read off the server's codes", () => {
  const hold = new ApiError(409, "held", { detail: { code: "artisan_possible_duplicate", message: "This may be X.", candidates: [candidate("a", 0.9)] } });
  expect(possibleDuplicateHold(hold)?.candidates[0].artisan.id).toBe("a");
  const clash = new ApiError(409, "clash", { detail: { code: "artisan_identity_conflict", message: "m" } });
  expect(possibleDuplicateHold(clash)).toBeNull();
  const merged = new ApiError(404, "gone", { detail: { code: "artisan_merged", survivorId: "s1" } });
  expect(mergedSurvivorId(merged)).toBe("s1");
  expect(mergedSurvivorId(new ApiError(404, "Record not found", { detail: "Record not found" }))).toBeNull();
});
