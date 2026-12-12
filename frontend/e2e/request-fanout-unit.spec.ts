import { expect, test } from "@playwright/test";

import { getWorkshopOversight, putWorkshopOversight } from "@/app/(protected)/officers/oversight";
import { resetMyWorkshopPosts } from "@/lib/myWorkshopPosts";

import { installSessionCookie } from "./support/fakeSessionCookie";

const realFetch = globalThis.fetch;

function installFakeWindow() {
  installSessionCookie("a-perfectly-good-token");
  (globalThis as Record<string, unknown>).window = {
    location: { pathname: "/media", protocol: "http:", assign: () => undefined, replace: () => undefined }
  };
}

function serveHeld(other: (url: string, method: string) => { status: number; body?: unknown }) {
  const asked: { url: string; method: string }[] = [];
  const held: ((body: unknown) => void)[] = [];
  (globalThis as Record<string, unknown>).fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const method = (init?.method ?? "GET").toUpperCase();
    asked.push({ url, method });
    if (method !== "GET") {
      const reply = other(url, method);
      return new Response(JSON.stringify(reply.body ?? {}), {
        status: reply.status,
        headers: { "content-type": "application/json" }
      });
    }
    return new Promise<Response>((resolve) => {
      held.push((body) =>
        resolve(new Response(JSON.stringify(body), { status: 200, headers: { "content-type": "application/json" } }))
      );
    });
  };
  const gets = () => asked.filter((a) => a.method === "GET");
  return {
    asked,
    gets,
    release: (i: number, body: unknown) => held[i](body),
    async heldCount(n: number) {
      for (let spin = 0; spin < 200 && held.length < n; spin += 1) await new Promise((r) => setTimeout(r, 0));
      expect(held.length).toBe(n);
    }
  };
}

test.beforeEach(() => {
  installFakeWindow();
  resetMyWorkshopPosts();
});

test.afterEach(() => {
  delete (globalThis as Record<string, unknown>).window;
  (globalThis as Record<string, unknown>).fetch = realFetch;
});

test("the reload after an oversight save never rides a read sent before the save", async () => {
  const server = serveHeld(() => ({ status: 200, body: { oversight: [{ capacity: "REGIONAL_DIRECTOR", userId: "u-new" }] } }));
  const stale = getWorkshopOversight("w1");
  await server.heldCount(1);
  await putWorkshopOversight("w1", { regionalDirectorId: "u-new" });
  const reload = getWorkshopOversight("w1");
  await server.heldCount(2);
  server.release(0, { workshopId: "w1", oversight: [{ capacity: "REGIONAL_DIRECTOR", userId: "u-old" }] });
  server.release(1, { workshopId: "w1", oversight: [{ capacity: "REGIONAL_DIRECTOR", userId: "u-new" }] });
  expect((await stale).oversight[0].userId).toBe("u-old");
  expect((await reload).oversight[0].userId).toBe("u-new");
});
