import { expect, test } from "@playwright/test";

import { newPasswordProblem } from "@/lib/passwordChange";

test("the confirmation is a real second box, checked before anything is sent", () => {
  expect(newPasswordProblem({ current: "temporary-1", next: "my-own-pass", confirm: "my-own-pazz" })).toMatch(/do not match/);
});
