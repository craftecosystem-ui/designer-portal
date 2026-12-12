import { expect, test } from "@playwright/test";

import { hasStoredOverride } from "@/components/settings/ApiKeysPanel";

test("a healthy override can still be cleared", () => {
  expect(hasStoredOverride({ source: "database" })).toBe(true);
  expect(hasStoredOverride({ source: "database", overrideUnreadable: false })).toBe(true);
});

test("an override that cannot be decrypted can be cleared — that is the whole point of it", () => {
  expect(hasStoredOverride({ source: "environment", overrideUnreadable: true })).toBe(true);
  expect(hasStoredOverride({ source: "unset", overrideUnreadable: true })).toBe(true);
});

test("a key with no stored row of its own offers nothing to clear", () => {
  expect(hasStoredOverride({ source: "environment" })).toBe(false);
  expect(hasStoredOverride({ source: "environment", overrideUnreadable: false })).toBe(false);
  expect(hasStoredOverride({ source: "unset" })).toBe(false);
  expect(hasStoredOverride({ source: "unset", overrideUnreadable: undefined })).toBe(false);
});
