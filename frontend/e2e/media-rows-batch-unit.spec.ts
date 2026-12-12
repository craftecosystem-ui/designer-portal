import { expect, test } from "@playwright/test";

import { ApiError } from "@/lib/api";
import { MEDIA_BATCH_MAX, fetchMediaRow, resetMediaRowBatching } from "@/lib/mediaRows";

type Reply = { status: number; body?: unknown };
type Handler = (url: URL) => Reply;

function stub(handler: Handler) {
  const calls: URL[] = [];
  const original = globalThis.fetch;
  globalThis.fetch = (async (input: unknown) => {
    const url = new URL(String(input), "https://designer-repository.vercel.app");
    calls.push(url);
    const reply = handler(url);
    if (reply.status === 0) throw new TypeError("Failed to fetch");
    return new Response(reply.body === undefined ? "" : JSON.stringify(reply.body), {
      status: reply.status,
      headers: { "Content-Type": "application/json" }
    });
  }) as typeof globalThis.fetch;
  return { calls, restore: () => void (globalThis.fetch = original) };
}

const row = (id: string) => ({ id, fileName: `${id}.jpg` });
const batchIds = (url: URL) => (url.searchParams.get("ids") ?? "").split(",").filter(Boolean);
const isBatch = (url: URL) => url.pathname.endsWith("/media/batch");
const singleId = (url: URL) => url.pathname.split("/").pop() ?? "";

test.beforeEach(() => resetMediaRowBatching());

test("more ids than the server's ceiling are split into several batches, never refused", async () => {
  const net = stub((url) => ({ status: 200, body: { items: batchIds(url).map(row), missing: [] } }));
  try {
    const ids = Array.from({ length: MEDIA_BATCH_MAX + 7 }, (_, index) => `m${index}`);
    const answers = await Promise.all(ids.map((id) => fetchMediaRow(id)));
    expect(answers).toHaveLength(ids.length);
    expect(net.calls).toHaveLength(2);
    expect(net.calls.map((url) => batchIds(url).length).sort((a, b) => a - b)).toEqual([7, MEDIA_BATCH_MAX]);
  } finally {
    net.restore();
  }
});

test("a server with no batch route (404) is asked one id at a time, now and for the rest of the tab", async () => {
  const net = stub((url) => (isBatch(url) ? { status: 404, body: { detail: "Not Found" } } : { status: 200, body: row(singleId(url)) }));
  try {
    const first = await Promise.all([fetchMediaRow("a"), fetchMediaRow("b")]);
    expect(first.map((answer) => answer.id)).toEqual(["a", "b"]);
    const later = await Promise.all([fetchMediaRow("c"), fetchMediaRow("d")]);
    expect(later.map((answer) => answer.id)).toEqual(["c", "d"]);
    expect(net.calls.filter(isBatch)).toHaveLength(1);
    expect(net.calls.filter((url) => !isBatch(url)).map(singleId).sort()).toEqual(["a", "b", "c", "d"]);
  } finally {
    net.restore();
  }
});

test("a batch that fails on the server costs no photograph but the one that is really broken", async () => {
  const net = stub((url) => {
    if (isBatch(url)) return { status: 500, body: { detail: "boom" } };
    return singleId(url) === "bad" ? { status: 500, body: { detail: "bad row" } } : { status: 200, body: row(singleId(url)) };
  });
  try {
    const [good, bad, also] = await Promise.allSettled([fetchMediaRow("good"), fetchMediaRow("bad"), fetchMediaRow("also")]);
    expect(good.status).toBe("fulfilled");
    expect(also.status).toBe("fulfilled");
    expect(bad.status).toBe("rejected");
    expect(((bad as PromiseRejectedResult).reason as ApiError).status).toBe(500);
    await Promise.allSettled([fetchMediaRow("x"), fetchMediaRow("y")]);
    expect(net.calls.filter(isBatch)).toHaveLength(2);
  } finally {
    net.restore();
  }
});
