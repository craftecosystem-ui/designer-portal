import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { ROUTE_GUARDS, canRunDesignWorkshops, ministrySurface } from "@/lib/permissions";

const ROOT = join(__dirname, "..");
const GLOBALS = join(ROOT, "app", "globals.css");

const MINISTRY_PATHS = [
  "/annual-plan",
  "/design-workshop-approvals",
  "/ministry-dashboard",
  "/ministry-exports",
  "/officers",
  "/officers/monitored",
  "/sanction-orders"
];

function ministryCss(): string {
  const bare = readFileSync(GLOBALS, "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  const from = bare.indexOf('[data-surface="ministry"]');
  expect(from, "the ministry block has left globals.css").toBeGreaterThan(-1);
  return bare.slice(from);
}

function ministrySelectors(): string[] {
  return ministryCss()
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.includes('[data-surface="ministry"]'));
}

test("ministrySurface agrees with the ministry rows, and with nothing else", () => {
  const flagged = ROUTE_GUARDS.filter((guard) => guard.ministry).map((guard) => guard.path);
  expect([...flagged].sort()).toEqual([...MINISTRY_PATHS].sort());

  for (const guard of ROUTE_GUARDS) {
    expect(
      ministrySurface(guard.path),
      `${guard.path}: the flag and ministrySurface() disagree`
    ).toBe(guard.ministry === true);
  }
});

test("the surface is inherited by a route's subtree and does not leak sideways", () => {
  expect(ministrySurface("/officers/monitored/ckq12345")).toBe(true);
  expect(ministrySurface("/annual-plan")).toBe(true);

  expect(ministrySurface("/officers")).toBe(true);

  expect(ministrySurface("/officers-elsewhere")).toBe(false);
  expect(ministrySurface("/annual-planning")).toBe(false);

  expect(ministrySurface("/dashboard")).toBe(false);
  expect(ministrySurface("/guide")).toBe(false);
  expect(ministrySurface("/")).toBe(false);
});

test("no ministry row is gated on canRunDesignWorkshops", () => {
  for (const guard of ROUTE_GUARDS) {
    if (!guard.ministry) continue;
    expect(
      guard.can,
      `${guard.path}: flagged ministry but gated on canRunDesignWorkshops — that is the designers' workspace`
    ).not.toBe(canRunDesignWorkshops);
  }
  expect(ministrySurface("/design-workshops")).toBe(false);
  expect(ministrySurface("/design-workshops/ckq12345")).toBe(false);
});

test("the guard table still has twenty-eight rows", () => {
  expect(ROUTE_GUARDS.length).toBe(28);
});

test("the scoped block never reaches a utility class", () => {
  for (const selector of ministrySelectors()) {
    for (const utility of [".text-purple-", ".bg-purple-", ".border-purple-", ".ring-purple-"]) {
      expect(
        selector,
        `the ministry block targets ${utility}* — that repaints StatusBadge across the app`
      ).not.toContain(utility);
    }
  }
});
