import { expect, test } from "@playwright/test";

import { outboxMintsClientKey } from "@/lib/offline";

test("the four guarded create routes get a key", () => {
  for (const endpoint of ["/workshops", "/products", "/tools", "/processes"]) {
    expect(outboxMintsClientKey({ endpoint, method: "POST" }), endpoint).toBe(true);
  }
});

test("a correction never gets one, whatever it is a correction to", () => {
  for (const endpoint of ["/workshops/w1", "/products/p1", "/tools/t1", "/processes/pr1"]) {
    expect(outboxMintsClientKey({ endpoint, method: "PATCH" }), endpoint).toBe(false);
  }
  expect(outboxMintsClientKey({ endpoint: "/products", method: "PATCH" })).toBe(false);
});
