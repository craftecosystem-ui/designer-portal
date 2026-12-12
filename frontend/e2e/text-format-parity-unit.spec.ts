import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { fieldFormatError } from "@/components/designworkshop/stageFieldFormats";
import { isPhoneNumberShaped, phoneValidationError, splitStoredPhone } from "@/lib/textFormats";
import type { DwField, DwTextFormat } from "@/lib/designWorkshops";

const VECTOR_TABLE = join(__dirname, "..", "..", "shared", "text-format-vectors.json");

type FormatVector = {
  format: string;
  value: string;
  error: string | null;
  note?: string;
};

const CASES: FormatVector[] = JSON.parse(readFileSync(VECTOR_TABLE, "utf8")).vectors;

function fieldWith(format: string): DwField {
  return { key: "underTest", label: "Under test", type: "TEXT", format: format as DwTextFormat } as DwField;
}

test("the shared table is not empty and covers every format the client knows", () => {
  expect(CASES.length).toBeGreaterThan(30);
  const covered = new Set(CASES.map((row) => row.format));
  for (const format of ["EMAIL", "PHONE_IN", "AADHAAR", "PEHCHAN", "PINCODE"]) {
    expect(covered.has(format), `no case for ${format}`).toBe(true);
  }
});

test("the browser and the handset agree on the shared vector table", () => {
  const disagreements: string[] = [];
  for (const row of CASES) {
    const got = fieldFormatError(fieldWith(row.format), row.value);
    if (got !== row.error) {
      disagreements.push(
        `format=${row.format || "(none)"} value=${JSON.stringify(row.value)}\n` +
          `  expected: ${JSON.stringify(row.error)}\n` +
          `  got:      ${JSON.stringify(got)}` +
          (row.note ? `\n  the case is here because: ${row.note}` : "")
      );
    }
  }
  expect(disagreements.join("\n\n"), "the browser does not match the shared table").toBe("");
});

test("a bare ten-digit legacy phone number survives re-coercion", () => {
  expect(splitStoredPhone("9876543210")).toEqual({ iso2: "IN", digits: "9876543210" });
  expect(phoneValidationError("9876543210")).toBeNull();
  expect(phoneValidationError("+91 9876543210")).toBeNull();
  expect(phoneValidationError("987654321")).toBe("Enter a 10-digit number for +91.");
});

test("a stored phone the box cannot show is still refused, and named", () => {
  expect(phoneValidationError("not a number")).toBe("Enter a 10-digit number for +91.");
  expect(isPhoneNumberShaped("not a number")).toBe(false);

  expect(phoneValidationError("abc9876543210def")).toBe("Enter a 10-digit number for +91.");
  expect(isPhoneNumberShaped("abc9876543210def")).toBe(false);

  expect(phoneValidationError("")).toBeNull();
  expect(phoneValidationError("   ")).toBeNull();

  for (const composed of ["+91 9876543210", "+44 20 7946 0958", "9876543210", "+919876543210", "0674-2345678"]) {
    expect(isPhoneNumberShaped(composed), composed).toBe(true);
  }
});

test("a format this build has never heard of enforces nothing", () => {
  expect(fieldFormatError(fieldWith("GSTIN"), "not a gstin")).toBeNull();
  expect(fieldFormatError(fieldWith(""), "anything at all")).toBeNull();
});
