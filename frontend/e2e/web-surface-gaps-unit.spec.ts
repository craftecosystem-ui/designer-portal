import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { dwDictationAllowance, forgetDictationAllowanceInFlight, rememberDictationAllowance } from "@/lib/designWorkshops";

const ROOT = join(__dirname, "..");
const read = (relative: string) => readFileSync(join(ROOT, relative), "utf8").split("\r\n").join("\n");

test("the panel names the stage the server names", () => {
  expect(read("components/designworkshop/CostFindingsPanel.tsx")).toContain(
    'export const COSTING_STAGE = "COSTING_MARKET_LINKAGE";'
  );
});

function interceptFetch(answer: () => Promise<Response>) {
  const calls: string[] = [];
  const original = globalThis.fetch;
  globalThis.fetch = ((input: RequestInfo | URL) => {
    calls.push(String(input));
    return answer();
  }) as typeof fetch;
  return { calls, restore: () => { globalThis.fetch = original; } };
}

const jsonResponse = (body: unknown) =>
  new Response(JSON.stringify(body), { status: 200, headers: { "content-type": "application/json" } });

const ALLOWANCE = { dictationsLimit: 20, dictationsUsed: 3, dictationsRemaining: 17, dictationDay: "2026-08-19" };

test("eleven microphones on one stage ask the server ONCE between them", async () => {
  forgetDictationAllowanceInFlight();
  const net = interceptFetch(() => Promise.resolve(jsonResponse(ALLOWANCE)));
  try {
    const answers = await Promise.all(Array.from({ length: 11 }, () => dwDictationAllowance()));
    expect(net.calls.length, "eleven callers, one round trip").toBe(1);
    expect(net.calls[0]).toContain("/design-workshops/dictation-allowance");
    for (const answer of answers) expect(answer).toEqual(ALLOWANCE);
  } finally {
    net.restore();
    forgetDictationAllowanceInFlight();
  }
});

test("a later stage reuses the answer for ten minutes instead of polling the server", async () => {
  forgetDictationAllowanceInFlight();
  const net = interceptFetch(() => Promise.resolve(jsonResponse(ALLOWANCE)));
  try {
    await dwDictationAllowance();
    await dwDictationAllowance();
    expect(net.calls.length, "two separate mounts, one request").toBe(1);
    forgetDictationAllowanceInFlight();
    await dwDictationAllowance();
    expect(net.calls.length, "a forgotten answer asks again").toBe(2);
  } finally {
    net.restore();
    forgetDictationAllowanceInFlight();
  }
});

test("a dictation's own count replaces the remembered allowance without a request", async () => {
  forgetDictationAllowanceInFlight();
  const net = interceptFetch(() => Promise.resolve(jsonResponse(ALLOWANCE)));
  try {
    rememberDictationAllowance({ ...ALLOWANCE, dictationsUsed: 4, dictationsRemaining: 16 });
    const answer = await dwDictationAllowance();
    expect(net.calls.length).toBe(0);
    expect(answer?.dictationsRemaining).toBe(16);
  } finally {
    net.restore();
    forgetDictationAllowanceInFlight();
  }
});

test("a courtesy pre-flight that fails resolves null and never throws", async () => {
  forgetDictationAllowanceInFlight();
  const offline = interceptFetch(() => Promise.reject(new TypeError("Failed to fetch")));
  try {
    await expect(dwDictationAllowance()).resolves.toBeNull();
  } finally {
    offline.restore();
  }
  const notDeployed = interceptFetch(() =>
    Promise.resolve(new Response(JSON.stringify({ detail: "Not Found" }), {
      status: 404,
      headers: { "content-type": "application/json" }
    }))
  );
  try {
    await expect(dwDictationAllowance()).resolves.toBeNull();
    expect(notDeployed.calls.length, "the failure is not cached as an answer").toBe(1);
  } finally {
    notDeployed.restore();
    forgetDictationAllowanceInFlight();
  }
});

test("the delete route has a client and is offered only where the server would allow it", () => {
  const panel = read("components/CollabPanel.tsx");
  expect(panel).toContain('apiFetch(`/data-access/comments/${comment.id}`, { method: "DELETE" })');
  expect(panel).toContain("user && canDeleteRecords ?");
  expect(panel).toContain('method: "PATCH"');
  expect(panel).toContain("deleteConfirm(");
  expect(panel).toContain("await load();");
});

const FIELD_INPUT = "components/designworkshop/FieldInput.tsx";

test("the tracing panel is NOT gated on there being a sibling photograph, and rectify still is", () => {
  const form = read(FIELD_INPUT);
  const rectify = form.indexOf("<SketchRectifyField");
  const trace = form.indexOf("<SketchTraceField targetLabel");
  expect(rectify).toBeGreaterThan(-1);
  expect(trace).toBeGreaterThan(rectify);
  expect(form.slice(0, rectify)).toContain("{sketchSources.length ? (");
  expect(form.slice(rectify, trace)).toContain("{offersDerivedDrawing ? (");
});
