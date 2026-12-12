import { expect, test } from "@playwright/test";
import {
  usageConsentGateOf
} from "../lib/usage";

test.describe("the consent gate is read, never derived", () => {

  test("a malformed gate is treated as absent rather than as permissive", () => {
    expect(usageConsentGateOf({ usageConsentGate: { required: "yes", reason: "x" } })).toBeNull();
    expect(usageConsentGateOf({ usageConsentGate: { required: true } })).toBeNull();
    expect(usageConsentGateOf({ usageConsentGate: "required" })).toBeNull();
  });
});
