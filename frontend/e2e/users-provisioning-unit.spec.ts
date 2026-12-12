import { expect, test } from "@playwright/test";

import {
  STANDING_LABEL,
  newAccountBody,
  passwordFrom,
  passwordHasEdgeSpace,
  rowOffers,
  rowStanding
} from "@/app/(protected)/users/accountAdmin";
import {
  ACCOUNT_PROVISIONER_ROLES,
  ROLES_BY_RANK,
  ROLE_RANK,
  assignableRoles,
  provisionableRoles,
  roleLabel
} from "@/lib/permissions";
import { createPasswordAccount, requirePasswordChange, setTemporaryPassword } from "@/lib/signIn";
import type { User, UserRole } from "@/lib/types";

let next = 0;
const account = (role: UserRole, extra: Partial<User> = {}): User =>
  ({
    id: `u-${role}-${next++}`,
    email: `${role.toLowerCase()}@example.org`,
    name: roleLabel(role),
    role,
    authProvider: "LOCAL",
    passwordSetAt: "2026-09-01T00:00:00.000Z",
    firstLoginAt: "2026-09-02T00:00:00.000Z",
    mustChangePassword: false,
    ...extra
  }) as User;

const BELOW_PROFESSOR = ROLES_BY_RANK.find((role) => ROLE_RANK[role] < ROLE_RANK.PROFESSOR) as UserRole;

test("the creation ceiling is strictly below one's own tier (owner's decision, 2026-10-16)", () => {
  for (const role of ACCOUNT_PROVISIONER_ROLES) {
    const actor = account(role);
    const offered = provisionableRoles(actor);
    expect(offered, role).not.toContain(role);
    for (const option of offered) expect(ROLE_RANK[option], `${role} offers ${option}`).toBeLessThan(ROLE_RANK[role]);
    for (const option of offered) expect(assignableRoles(actor), role).toContain(option);
    expect(offered).toEqual(ROLES_BY_RANK.filter((option) => offered.includes(option)));
  }
  expect(provisionableRoles(account("MINISTRY_ADMIN"))).not.toContain("ADMIN");
  expect(provisionableRoles(account("ADMIN"))).not.toContain("ADMIN");
  expect(provisionableRoles(account("ADMIN"))).not.toContain("MASTER_ADMIN");
  expect(provisionableRoles(account("MASTER_ADMIN"))).toContain("ADMIN");
  expect(provisionableRoles(account("MASTER_ADMIN"))).not.toContain("MASTER_ADMIN");
});

const MINISTRY_POWERS = { provision: true, admin: false };
const ADMIN_POWERS = { provision: true, admin: true };
const PROMOTER_POWERS = { provision: false, admin: false };

test("a ministry admin gets the password actions on an account below it, and no Delete and no grant", () => {
  const ministry = account("MINISTRY_ADMIN");
  const offers = rowOffers(ministry, account(BELOW_PROFESSOR), MINISTRY_POWERS);
  expect(offers.standing).toBe("MANAGED");
  expect(offers.changeRole).toBe(true);
  expect(offers.editDetails).toBe(true);
  expect(offers.passwordLink).toBe(true);
  expect(offers.requirePasswordChange).toBe(true);
  expect(offers.temporaryPassword).toBe(true);
  expect(offers.remove, "deleting stays an admin's").toBe(false);
  expect(offers.grants, "granting a capability stays an admin's").toBe(false);
});

test("an admin adds Delete, and the capability boxes only below Professor", () => {
  const admin = account("ADMIN");
  const below = rowOffers(admin, account(BELOW_PROFESSOR), ADMIN_POWERS);
  expect(below.remove).toBe(true);
  expect(below.grants).toBe(true);
  const professor = rowOffers(admin, account("PROFESSOR"), ADMIN_POWERS);
  expect(professor.remove).toBe(true);
  expect(professor.grants, "Professor and above hold every capability already").toBe(false);
});

test("the tiers that only promote get the role picker and nothing else", () => {
  const offers = rowOffers(account("PROFESSOR"), account(BELOW_PROFESSOR), PROMOTER_POWERS);
  expect(offers.changeRole).toBe(true);
  for (const key of ["editDetails", "passwordLink", "requirePasswordChange", "temporaryPassword", "remove", "grants"] as const) {
    expect(offers[key], key).toBe(false);
  }
});

test("a row with no controls says why: You, Above your tier, Peer tier", () => {
  expect(STANDING_LABEL).toEqual({ SELF: "You", ABOVE: "Above your role", PEER: "Same role as yours" });

  const ministry = account("MINISTRY_ADMIN");
  expect(rowStanding(ministry, ministry)).toBe("SELF");
  expect(rowStanding(ministry, account("ADMIN"))).toBe("ABOVE");
  expect(rowStanding(ministry, account("MINISTRY_ADMIN"))).toBe("PEER");

  const master = account("MASTER_ADMIN");
  expect(rowStanding(master, master)).toBe("SELF");
  const self = rowOffers(master, master, ADMIN_POWERS);
  expect(self.temporaryPassword || self.requirePasswordChange || self.remove || self.changeRole).toBe(false);
  const other = rowOffers(master, account("MASTER_ADMIN"), ADMIN_POWERS);
  expect(other.standing).toBe("PEER");
  expect(other.temporaryPassword || other.remove || other.changeRole).toBe(false);
});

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
