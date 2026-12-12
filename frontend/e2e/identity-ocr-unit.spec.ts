import { expect, test } from "@playwright/test";

import { aadhaarValidationError } from "@/components/forms/AadhaarField";
import {
  identityChoices,
  type DwIdentityOcrResult
} from "@/lib/designWorkshops";

const LIVE_PAYLOAD: DwIdentityOcrResult = JSON.parse(`
{
  "aadhaarCandidates": [
    {
      "value": "234567890124",
      "kind": "AADHAAR",
      "confidence": 0.8,
      "masked": "XXXX XXXX 0124"
    }
  ],
  "pehchanCandidates": [],
  "rejectedAadhaarCount": 0,
  "provider": "gemini",
  "requiresConfirmation": true
}
`);

test("the live payload yields the candidate the reader used to miss entirely", () => {
  const choices = identityChoices(LIVE_PAYLOAD, "AADHAAR", aadhaarValidationError);
  expect(choices).toHaveLength(1);
  expect(choices[0].value).toBe("234567890124");
  expect(choices[0].kind).toBe("AADHAAR");
  expect(choices[0].confidence).toBe(0.8);

  expect(identityChoices({ number: "234567890124" } as DwIdentityOcrResult, "AADHAAR", aadhaarValidationError)).toEqual([]);
});

test("a candidate that fails the checksum is refused, not offered with a warning", () => {
  const result: DwIdentityOcrResult = {
    aadhaarCandidates: [{ value: "234567890124" }, { value: "234567890123" }],
    pehchanCandidates: []
  };
  const choices = identityChoices(result, "AADHAAR", aadhaarValidationError);
  expect(choices.map((choice) => choice.value)).toEqual(["234567890124"]);
});
