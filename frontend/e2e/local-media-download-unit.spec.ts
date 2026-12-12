import { expect, test } from "@playwright/test";

import { extensionForMime, localMediaFileName } from "@/lib/localMediaDownload";

const AT = new Date(2026, 9, 16, 14, 30, 5);

test.describe("extensionForMime", () => {

  test("matches exactly, never by substring, and answers null when it does not know", () => {
    expect(extensionForMime("application/vnd.something-pdf")).toBeNull();
    expect(extensionForMime("")).toBeNull();
    expect(extensionForMime(null)).toBeNull();
    expect(extensionForMime("application/octet-stream")).toBeNull();
  });
});

test.describe("localMediaFileName", () => {

  test("makes a name safe for a file system", () => {
    expect(localMediaFileName({ name: 'a/b:c*?"<>|.png', mimeType: "image/png", now: AT })).toBe("a-b-c-.png");
    expect(localMediaFileName({ name: "..hidden.pdf", mimeType: "application/pdf", now: AT })).toBe("hidden.pdf");
  });
});
