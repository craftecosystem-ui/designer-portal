import { expect, test } from "@playwright/test";

import type { TwoFactorStatus } from "@/lib/twoFactor";
import { twoStepSwitchView } from "@/lib/twoStepSwitch";

const off: TwoFactorStatus = { enabled: false, pending: false, recovery_codes_remaining: 0, enabled_at: null };
const pending: TwoFactorStatus = { ...off, pending: true };

test("a setup left unfinished reads Off and offers to start again — never On", () => {
  const view = twoStepSwitchView(pending, "idle");
  expect(view.checked).toBe(false);
  expect(view.statusLine).toMatch(/^Off · You started setting this up and did not finish/);
});
