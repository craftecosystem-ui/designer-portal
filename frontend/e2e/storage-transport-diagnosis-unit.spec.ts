import { expect, test } from "@playwright/test";

import { FAILURE_TRIAGE, isTransient, triageFailure } from "@/lib/failureTriage";
import {
  StorageTransportError,
  type StorageReach,
  type StorageTransportFacts
} from "@/lib/media";

const FACTS: StorageTransportFacts = {
  bytesMoved: false,
  sentBytes: 0,
  totalBytes: 4_200_000,
  bucketOrigin: "https://s3.dualstack.ap-south-1.amazonaws.com",
  pageOrigin: "https://designer-repository.vercel.app",
  reach: "unmeasured"
};

const REACHES: StorageReach[] = ["unmeasured", "no-route", "site-refused", "reads-allowed"];

function transport(overrides: Partial<StorageTransportFacts> = {}): StorageTransportError {
  return new StorageTransportError({ ...FACTS, ...overrides }, "https://s3.example/media/x/y.jpg");
}

test("a transport failure is still `unreachable`, so the drains keep the designer's bytes", () => {
  for (const reach of REACHES) {
    const verdict = triageFailure(transport({ reach }));
    expect(verdict.kind, reach).toBe("unreachable");
    expect(verdict.drain, reach).toBe(FAILURE_TRIAGE.unreachable.drain);
    expect(verdict.retry, reach).toBe(FAILURE_TRIAGE.unreachable.retry);
    expect(isTransient(transport({ reach })), reach).toBe(true);
  }
});
