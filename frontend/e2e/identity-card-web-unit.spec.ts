import { expect, test } from "@playwright/test";

import { aadhaarValidationError } from "@/components/forms/AadhaarField";
import { identityCandidatesFromText } from "@/lib/identityCardText";

const read = (text: string) => identityCandidatesFromText(text, aadhaarValidationError);

const SERVER_FIXTURES: Record<string, { text: string; aadhaar: string[]; rejected: number }> = {
  vid_only: {
    text: "Ramesh Kumar Meena\nVID : 2345 6789 0124 0831\nBagru, Jaipur\n",
    aadhaar: [],
    rejected: 0
  },
  misread: { text: "AADHAAR 234567890123", aadhaar: [], rejected: 1 },
  whole_card: {
    text:
      "Government of India\nRamesh Kumar Meena\nDOB: 14/08/1979\nMale\n" +
      "VID : 9123 4567 8901 2345\nEnrolment No.: 1234/56789/01234\n" +
      "Address: Bagru, Jaipur, Rajasthan 303007\n2345 6789 0124\nAadhaar - Aam Aadmi ka Adhikar\n",
    aadhaar: ["234567890124"],
    rejected: 0
  }
};

test("the browser's rule and the server's rule answer identically", () => {
  for (const [name, expected] of Object.entries(SERVER_FIXTURES)) {
    const outcome = read(expected.text);
    expect(outcome.aadhaar, name).toEqual(expected.aadhaar);
    expect(outcome.rejectedCount, name).toBe(expected.rejected);
  }
});
