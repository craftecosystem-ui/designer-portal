import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

const read = (...parts: string[]) => readFileSync(join(__dirname, "..", ...parts), "utf8");

const SET_PASSWORD = read("app", "set-password", "page.tsx");

const SUBMIT = (() => {
  const from = SET_PASSWORD.indexOf("const submit = useCallback(");
  return from < 0 ? "" : SET_PASSWORD.slice(from, SET_PASSWORD.indexOf("if (done) {", from));
})();

test("a successful redemption clears the session before the way out is drawn", () => {
  expect(SUBMIT, "the submit was located").toContain("await setPasswordWithLink(token, password);");
  const redeemed = SUBMIT.indexOf("await setPasswordWithLink(token, password);");
  const cleared = SUBMIT.indexOf("clearSession();");
  const done = SUBMIT.indexOf("setDone(true);");
  expect(cleared, "the session is cleared").toBeGreaterThan(redeemed);
  expect(cleared).toBeLessThan(done);
  expect(SET_PASSWORD).toMatch(/const \{ clearSession \} = useAuth\(\);/);
});
