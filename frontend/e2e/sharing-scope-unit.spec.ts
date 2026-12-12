import { expect, test } from "@playwright/test";

import {
  classifyChange,
  covers,
  scopeKey,
  scopeKeysOf,
  scopeRemoval,
  splitScopeKey,
  standingsBy,
  type Scope,
  type Standing
} from "@/lib/sharingScope";
import type { DataAccessGrant } from "@/lib/types";

function standing(over: Partial<Standing> = {}): Standing {
  return { status: "GRANTED", tier: "COMMENT", allData: false, keys: new Set<string>(), ...over };
}

function scope(over: Partial<Scope> = {}): Scope {
  return { allData: false, keys: new Set<string>(), ...over };
}

test("a scope key round-trips, and splitting keeps the whole id", () => {
  expect(scopeKey("artisan", "ckabc123")).toBe("artisan::ckabc123");
  expect(splitScopeKey("artisan::ckabc123")).toEqual({ recordType: "artisan", recordId: "ckabc123" });
  expect(splitScopeKey("media::a::b")).toEqual({ recordType: "media", recordId: "a::b" });
});

test("standings index the grant rows by person, keyed as scope items are", () => {
  const rows = [
    {
      id: "g1",
      ownerId: "owner",
      granteeId: "priya",
      status: "GRANTED",
      tier: "EDIT",
      allData: false,
      scopeItems: [
        { recordType: "craft", recordId: "c1" },
        { recordType: "process", recordId: "p1" }
      ]
    }
  ] as unknown as DataAccessGrant[];
  const map = standingsBy(rows, "granteeId");
  expect(map.get("priya")?.tier).toBe("EDIT");
  expect([...(map.get("priya")?.keys ?? [])].sort()).toEqual(["craft::c1", "process::p1"]);
  expect([...scopeKeysOf(rows[0])].sort()).toEqual(["craft::c1", "process::p1"]);
});

test("all-data covers everything, and nothing but all-data covers all-data", () => {
  expect(covers(scope({ allData: true }), scope({ keys: new Set(["artisan::a"]) }))).toBe(true);
  expect(covers(scope({ keys: new Set(["artisan::a"]) }), scope({ allData: true }))).toBe(false);
});

test("a narrower scope at the same tier is a REDUCE, not a raise", () => {
  const held = standing({ tier: "EDIT", keys: new Set(["artisan::a", "artisan::b"]) });
  expect(classifyChange(held, { ...scope({ keys: new Set(["artisan::a"]) }), tier: "EDIT" })).toBe("reduce");
});

test("a lower tier over the SAME records is still a reduce", () => {
  const held = standing({ tier: "EDIT", allData: true });
  expect(classifyChange(held, { ...scope({ allData: true }), tier: "DOWNLOAD" })).toBe("reduce");
});

test("a person with no grant, or a non-GRANTED one, is new rather than reduced", () => {
  expect(classifyChange(undefined, { ...scope({ allData: true }), tier: "DOWNLOAD" })).toBe("new");
  expect(
    classifyChange(standing({ status: "PENDING", tier: "EDIT", allData: true }), {
      ...scope({ keys: new Set(["artisan::a"]) }),
      tier: "DOWNLOAD"
    })
  ).toBe("new");
});

test("same tier and same reach is 'same'; a wider reach is a raise", () => {
  const held = standing({ tier: "COMMENT", keys: new Set(["artisan::a"]) });
  expect(classifyChange(held, { ...scope({ keys: new Set(["artisan::a"]) }), tier: "COMMENT" })).toBe("same");
  expect(classifyChange(held, { ...scope({ allData: true }), tier: "COMMENT" })).toBe("raise");
});

test("widening to all data removes nothing, even from a subset holder", () => {
  const held = standing({ keys: new Set(["artisan::a", "product::p"]) });
  expect(scopeRemoval(held, scope({ allData: true }))).toEqual({ kind: "none" });
});

test("an all-data holder narrowed to a subset loses everything, and there is no list to give", () => {
  const held = standing({ allData: true });
  expect(scopeRemoval(held, scope({ keys: new Set(["artisan::a"]) }))).toEqual({ kind: "allData" });
});

test("a subset narrowed names exactly the keys that leave", () => {
  const held = standing({ keys: new Set(["artisan::a", "product::p", "craft::c"]) });
  const removal = scopeRemoval(held, scope({ keys: new Set(["artisan::a"]) }));
  expect(removal.kind).toBe("records");
  expect(removal.kind === "records" ? [...removal.keys].sort() : []).toEqual(["craft::c", "product::p"]);
});

test("a subset that is kept whole removes nothing, even when the new scope is bigger", () => {
  const held = standing({ keys: new Set(["artisan::a"]) });
  expect(scopeRemoval(held, scope({ keys: new Set(["artisan::a", "tool::t"]) }))).toEqual({ kind: "none" });
});

test("removal is computed on keys, so a type the picker cannot name is still reported as leaving", () => {
  const held = standing({ keys: new Set(["artisan::a", "media::m1", "media::m2"]) });
  const removal = scopeRemoval(held, scope({ keys: new Set(["artisan::a"]) }));
  expect(removal.kind === "records" ? removal.keys.length : 0).toBe(2);
});
