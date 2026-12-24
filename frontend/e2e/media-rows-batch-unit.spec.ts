import { expect, test } from "@playwright/test";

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
