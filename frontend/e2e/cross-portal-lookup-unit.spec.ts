import { expect, test } from "@playwright/test";

import {
  consentLabel,
  keepTypedPehchan,
  prefillFromMatch,
  SHARED_FIELDS_FALLBACK,
  type CrossPortalMatch
} from "@/lib/crossPortal";

const MATCH: CrossPortalMatch = {
  remoteArtisanId: "fr1",
  matchedBy: "AADHAAR",
  fields: {
    name: " Meena Devi ",
    gender: "Female",
    dateOfBirth: "1980-05-01T00:00:00",
    pehchanCardAvailable: true,
    pehchanCardNumber: "PEH12345",
    experienceYears: 0,
    phone: "",
    place: "Bhuj"
  },
  identityFields: ["name", "localName", "gender", "dateOfBirth", "pehchanCardAvailable", "pehchanCardNumber"],
  craft: { code: "bandhani", name: "Bandhani", craftId: "c-local", craftName: "Bandhej" },
  statedAddress: { state: "Gujarat", district: "Kachchh", village: null }
};

test("a match fills the form's fields and leaves blanks alone", () => {
  const prefill = prefillFromMatch(MATCH);
  expect(prefill.name).toBe("Meena Devi");
  expect(prefill.dateOfBirth).toBe("1980-05-01");
  expect(prefill.experienceYears).toBe(0);
  expect(prefill.craftId).toBe("c-local");
  expect(prefill.phone).toBeUndefined();
  expect(prefill).not.toHaveProperty("aadhaarNumber");
});

test("the consent tick names everything a lookup sends", () => {
  for (const item of ["phone number", "address", "place", "craft", "date of birth", "Pehchan card"]) {
    expect(SHARED_FIELDS_FALLBACK).toContain(item);
  }
  expect(consentLabel("name and phone number")).toBe(
    "The artisan agrees to share their name and phone number between the two portals"
  );
});

test("a typed Pehchan number survives a match that has none", () => {
  const aadhaarOnly = prefillFromMatch({ ...MATCH, fields: { ...MATCH.fields, pehchanCardNumber: null, pehchanCardAvailable: false } });
  expect(keepTypedPehchan(aadhaarOnly, "PEH777")).toMatchObject({ pehchanCardAvailable: true, pehchanCardNumber: "PEH777" });
  expect(keepTypedPehchan(prefillFromMatch(MATCH), "PEH777").pehchanCardNumber).toBe("PEH12345");
  expect(keepTypedPehchan(aadhaarOnly, null)).toEqual(aadhaarOnly);
});
