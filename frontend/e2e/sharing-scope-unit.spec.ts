import { expect, test } from "@playwright/test";

import {
  classifyChange,
  covers,
  scopeKey,
  scopeRemoval,
  splitScopeKey,
  type Scope,
  type Standing
} from "@/lib/sharingScope";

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
