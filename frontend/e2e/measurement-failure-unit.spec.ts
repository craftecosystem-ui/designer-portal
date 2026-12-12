import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";
import {
  MEASUREMENT_TIMEOUT_MS
} from "@/lib/media";

const REPO = join(__dirname, "..", "..");

test("the client waits LONGER than the server's own provider budget", () => {
  const ai = readFileSync(join(REPO, "backend", "app", "services", "ai.py"), "utf8");
  const budgets = [...ai.matchAll(/timeout=(\d+),/g)].map((match) => Number(match[1]));
  expect(budgets, "has the provider call lost its timeout?").toContain(90);
  expect(MEASUREMENT_TIMEOUT_MS).toBeGreaterThan(90 * 1000);
});
