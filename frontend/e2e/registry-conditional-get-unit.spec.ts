import { expect, test } from "@playwright/test";

import { apiFetch } from "../lib/api";

type Sent = { url: string; init: RequestInit };

function installFetch(respond: () => Response): Sent[] {
  const sent: Sent[] = [];
  (globalThis as Record<string, unknown>).fetch = async (url: string, init: RequestInit) => {
    sent.push({ url: String(url), init });
    return respond();
  };
  return sent;
}

test.afterEach(() => {
  delete (globalThis as Record<string, unknown>).fetch;
});

test("every other request still refuses the store", async () => {
  const sent = installFetch(() => new Response("[]", { status: 200, headers: { "content-type": "application/json" } }));

  await apiFetch("/artisans?page=1");

  expect(sent).toHaveLength(1);
  expect(
    sent[0].init.cache,
    "a list served from a stale store is indistinguishable from a place with no records"
  ).toBe("no-store");
});

test("a caller cannot reach the browser cache sideways through RequestInit", async () => {
  const sent = installFetch(() => new Response("[]", { status: 200, headers: { "content-type": "application/json" } }));

  await apiFetch("/artisans?page=1", { cache: "force-cache" });

  expect(
    sent[0].init.cache,
    "the named option is the only door; keep `cache` set AFTER the spread in apiFetch"
  ).toBe("no-store");
});
