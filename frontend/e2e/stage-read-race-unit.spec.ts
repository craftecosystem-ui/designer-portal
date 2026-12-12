import { expect, test } from "@playwright/test";

import { serverReadPredatesPush } from "@/lib/designWorkshopStore";

const T = 1_760_000_000_000;

test("a push that completed after the read left makes the read stale", () => {
  expect(serverReadPredatesPush({ lastPushedAt: T + 40 }, T)).toBe(true);
  expect(serverReadPredatesPush({ lastPushedAt: T }, T)).toBe(true);
});
