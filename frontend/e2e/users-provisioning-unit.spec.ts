import { expect, test } from "@playwright/test";

import { newAccountBody, passwordFrom, passwordHasEdgeSpace } from "@/app/(protected)/users/accountAdmin";
import { ROLES_BY_RANK, ROLE_RANK } from "@/lib/permissions";
import { createPasswordAccount, requirePasswordChange, setTemporaryPassword } from "@/lib/signIn";
import type { UserRole } from "@/lib/types";

const BELOW_PROFESSOR = ROLES_BY_RANK.find((role) => ROLE_RANK[role] < ROLE_RANK.PROFESSOR) as UserRole;

test("the password is read exactly as typed, and an edge space is noticed rather than removed", () => {
  const form = new FormData();
  form.set("password", "  hand over this  ");
  expect(passwordFrom(form)).toBe("  hand over this  ");
  expect(passwordFrom(new FormData())).toBe("");
  expect(passwordHasEdgeSpace(" leading")).toBe(true);
  expect(passwordHasEdgeSpace("trailing ")).toBe(true);
  expect(passwordHasEdgeSpace("in the middle")).toBe(false);
  expect(passwordHasEdgeSpace("")).toBe(false);
});

type Sent = { url: string; method: string; body: unknown };

const realFetch = globalThis.fetch;
let sent: Sent[] = [];

test.beforeEach(() => {
  sent = [];
  (globalThis as Record<string, unknown>).fetch = async (url: string, init: RequestInit = {}) => {
    sent.push({ url: String(url), method: String(init.method ?? "GET"), body: init.body ? JSON.parse(String(init.body)) : null });
    return new Response(JSON.stringify({ id: "u-1", email: "a@example.org", name: "A", role: "PROFESSOR" }), {
      status: 200,
      headers: { "content-type": "application/json" }
    });
  };
});

test.afterEach(() => {
  globalThis.fetch = realFetch;
});

test("requirePasswordChange raises the flag and touches nothing else", async () => {
  await requirePasswordChange("u-1");
  expect(sent).toHaveLength(1);
  expect(sent[0].method).toBe("PATCH");
  expect(sent[0].url).toMatch(/\/api\/users\/u-1$/);
  expect(sent[0].body).toEqual({ mustChangePassword: true });
});

test("setTemporaryPassword sends the password untrimmed and the flag in BOTH directions", async () => {
  await setTemporaryPassword("u-1", " spaced out ", false);
  expect(sent[0].method).toBe("PATCH");
  expect(sent[0].url).toMatch(/\/api\/users\/u-1$/);
  expect(sent[0].body).toEqual({ password: " spaced out ", mustChangePassword: false });
  await setTemporaryPassword("u-1", "another one", true);
  expect(sent[1].body).toEqual({ password: "another one", mustChangePassword: true });
});

test("createPasswordAccount posts exactly the body it is given", async () => {
  const body = newAccountBody(
    {
      name: "N",
      email: "n@example.org",
      role: BELOW_PROFESSOR,
      password: "eight chars ",
      mustChangePassword: true,
      canManageQuestionnaire: false,
      canDownloadDataset: false
    },
    { admin: false }
  );
  await createPasswordAccount(body);
  expect(sent[0].method).toBe("POST");
  expect(sent[0].url).toMatch(/\/api\/users$/);
  expect(sent[0].body).toEqual(body);
});
