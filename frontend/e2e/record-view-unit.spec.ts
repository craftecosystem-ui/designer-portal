import { expect, test } from "@playwright/test";

import { artisanFields } from "@/components/records/recordFields";
import { canUpdateRecord, type ViewableRecord } from "@/lib/recordView";
import type { Artisan, User, UserRole } from "@/lib/types";

function account(role: UserRole): User {
  return { id: `u-${role}`, email: `${role.toLowerCase()}@example.org`, name: role, role } as User;
}

const KINDS: ViewableRecord[] = ["artisan", "product", "tool", "process", "craft", "workshop", "interview", "media"];

test.describe("Update is drawn only for a reader whose save would land", () => {
  test("signed out sees no Update anywhere", () => {
    for (const kind of KINDS) expect(canUpdateRecord(null, kind), kind).toBe(false);
  });

  test("a file never offers Update, whatever the role", () => {
    expect(canUpdateRecord(account("MASTER_ADMIN"), "media")).toBe(false);
  });

  test("crafts and workshops follow require_craft_manager / require_workshop_manager — Professor and above", () => {
    for (const kind of ["craft", "workshop"] as const) {
      expect(canUpdateRecord(account("RESEARCHER"), kind), kind).toBe(false);
      expect(canUpdateRecord(account("DESIGNER"), kind), kind).toBe(false);
      expect(canUpdateRecord(account("PROFESSOR"), kind), kind).toBe(true);
      expect(canUpdateRecord(account("ADMIN"), kind), kind).toBe(true);
    }
  });

  test("the field records and interviews keep their PATCH gate of a plain sign-in", () => {
    for (const kind of ["artisan", "product", "tool", "process", "interview"] as const) {
      expect(canUpdateRecord(account("CROWDSOURCE_VOLUNTEER"), kind), kind).toBe(true);
    }
  });
});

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
