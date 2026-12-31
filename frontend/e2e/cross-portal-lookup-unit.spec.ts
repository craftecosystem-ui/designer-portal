import { expect, test } from "@playwright/test";

import { placeAfterPrefill, stillAsFilled } from "@/components/forms/statedPrefill";
import {
  consentLabel,
  keepTypedPehchan,
  prefillFromMatch,
  refilledFields,
  SHARED_FIELDS_FALLBACK,
  takenFromMatch,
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

test("another match leaves nothing of the one before and keeps what was typed", () => {
  expect(takenFromMatch("98250", "98250", undefined, "")).toBe("");
  expect(takenFromMatch("typed", "98250", undefined, "")).toBe("typed");
  expect(takenFromMatch("98250", undefined, undefined, "")).toBe("98250");
  expect(takenFromMatch("98250", "98250", "94140", "")).toBe("94140");

  const typed = { gender: "Female", experienceYears: "0", experienceMonths: "", phone: "9825012345" };
  expect(refilledFields(typed, {}, {})).toEqual([]);
  expect(refilledFields(typed, {}, { phone: "+91 9414012345" })).toEqual(["phone"]);
  expect(refilledFields(typed, { phone: "+91 98250 12345", experienceYears: 0, gender: "Male" }, {})).toEqual(["experienceYears", "phone"]);

  const source = "Field Repository";
  const first = { key: 1, state: "Gujarat", district: "Kachchh", village: "Nirona", source };
  const none = { key: 2, source };
  const empty = { state: "", district: "", village: "" };
  const filled = placeAfterPrefill(empty, null, first);
  expect(filled).toEqual({ state: "Gujarat", district: "Kachchh", village: "Nirona" });
  expect(placeAfterPrefill(filled, first, none)).toEqual(empty);
  expect(placeAfterPrefill({ ...filled, state: "Assam", district: "Kamrup" }, first, none)).toEqual({ state: "Assam", district: "Kamrup", village: "" });
  expect(placeAfterPrefill(filled, first, { ...none, state: "Assam" })).toEqual({ state: "Assam", district: "", village: "" });
  const kept = { ...first, key: 9, keepsChosen: true };
  expect(placeAfterPrefill({ state: "Assam", district: "Kamrup", village: "" }, null, kept)).toMatchObject({ state: "Assam", district: "Kamrup" });
  expect(placeAfterPrefill(empty, null, kept).state).toBe(filled.state);
  const elsewhere = { key: 10, state: "Karnataka", district: "Dharwad", source, keepsChosen: true };
  expect(placeAfterPrefill(filled, kept, elsewhere, true), "a typed village keeps the whole address").toEqual(filled);
  expect(placeAfterPrefill(filled, kept, { key: 0, source, keepsChosen: true }, true)).toEqual(filled);
  expect(placeAfterPrefill(filled, kept, elsewhere)).toEqual({ state: "Karnataka", district: "Dharwad", village: "" });
  expect(stillAsFilled(filled, kept)).toBe(true);
  expect(stillAsFilled({ ...filled, district: "Bhuj" }, kept)).toBe(false);
  expect(stillAsFilled(filled, null)).toBe(false);
});
