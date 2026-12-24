import { expect, test } from "@playwright/test";

import { artisanFields } from "@/components/records/recordFields";
import type { Artisan } from "@/lib/types";

test.describe("the read-only page prints what the list prints, and no more", () => {
  const artisan = {
    id: "a1",
    name: "Kamla Devi",
    place: "Bagru",
    status: "APPROVED",
    aadhaarNumber: "234123412346",
    pehchanCardAvailable: true,
    pehchanCardNumber: "RJ-1234-5678",
    notes: "  ",
    createdAt: "2026-10-01T10:00:00.000Z"
  } as Artisan;

  test("never the Aadhaar or Pehchan digits — only that a card is on file", () => {
    const printed = artisanFields(artisan);
    const all = printed.map((row) => row.value).join(" | ");
    expect(all).not.toContain("234123412346");
    expect(all).not.toContain("2346");
    expect(all).not.toContain("RJ-1234-5678");
    expect(printed.find((row) => row.label === "Aadhaar number")?.value).toBe("On file");
    expect(printed.find((row) => row.label === "Pehchan card number")?.value).toBe("On file");
  });
});
