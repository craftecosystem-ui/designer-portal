import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import {
  EMPTY_GRID_STATE,
  GRID_ANALYZING_STATUS,
  GRID_DISCARDED_STATUS,
  GRID_FAILED_STATUS,
  GRID_GROUP_HINTS,
  GRID_SECTION_HINT,
  GRID_UNREADABLE_STATUS,
  formatGridInches,
  gridFailureStatus,
  gridReduce,
  type GridEvent,
  type GridState,
  type GridWrite
} from "@/components/media/gridProposal";
import { ApiError } from "@/lib/api";
import { LocalRefusalError } from "@/lib/failureTriage";
import type { MeasurementAnalysisResponse } from "@/lib/media";

const ROOT = join(__dirname, "..");
const ANDROID_MAIN = join(
  ROOT,
  "..",
  "android",
  "app",
  "src",
  "main",
  "java",
  "com",
  "designprototype",
  "workshop",
  "MainActivity.kt"
);

function answered(analysis: MeasurementAnalysisResponse["analysis"]): MeasurementAnalysisResponse {
  return {
    available: true,
    status: "COMPLETED",
    analysis,
    method: "VISION_MODEL",
    provider: "gemini",
    modelId: "gemini-2.5-flash-lite",
    selfReportedConfidence: 0.8,
    confidenceIsCalibrated: false,
    requiresAcceptance: true,
    methodMarker: {
      method: "VISION_MODEL",
      provider: "gemini",
      modelId: "gemini-2.5-flash-lite",
      selfReportedConfidence: 0.8
    }
  };
}

function run(events: GridEvent[], from: GridState = EMPTY_GRID_STATE) {
  let state = from;
  const writes: GridWrite[] = [];
  for (const event of events) {
    const step = gridReduce(state, event);
    state = step.state;
    if (step.write) writes.push(step.write);
  }
  return { state, writes };
}

test("every way an offer can end without acceptance ends with nothing written", () => {
  const offered = run([
    { type: "CAPTURE", group: "lengthBreadth" },
    { type: "ANALYSIS", group: "lengthBreadth", response: answered({ lengthInches: 3.5, breadthInches: 2 }) }
  ]).state;

  const discarded = run([{ type: "DISCARD", group: "lengthBreadth" }], offered);
  expect(discarded.writes).toEqual([]);
  expect(discarded.state.proposals.lengthBreadth).toBeUndefined();
  expect(discarded.state.status.lengthBreadth).toBe(GRID_DISCARDED_STATUS);

  const unchecked = run([{ type: "DISCARD", group: "lengthBreadth", clearStatus: true }], offered);
  expect(unchecked.writes).toEqual([]);
  expect(unchecked.state.status.lengthBreadth).toBeUndefined();

  const recaptured = run([{ type: "CAPTURE", group: "lengthBreadth" }], offered);
  expect(recaptured.writes).toEqual([]);
  expect(recaptured.state.proposals.lengthBreadth).toBeUndefined();
  expect(recaptured.state.status.lengthBreadth).toBe(GRID_ANALYZING_STATUS);

  const failed = run([{ type: "FAILURE", group: "lengthBreadth", error: new Error("boom") }], offered);
  expect(failed.writes).toEqual([]);
  expect(failed.state.proposals.lengthBreadth).toBeUndefined();
});

test("an accept with nothing on offer writes nothing at all", () => {
  const { writes, state } = run([{ type: "ACCEPT", group: "lengthBreadth" }]);
  expect(writes).toEqual([]);
  expect(state).toEqual(EMPTY_GRID_STATE);
});

test("half a reading is still an offer, and no reading at all is not an error", () => {
  const half = run([
    { type: "ANALYSIS", group: "lengthBreadth", response: answered({ lengthInches: 3.5, breadthInches: null }) },
    { type: "ACCEPT", group: "lengthBreadth" }
  ]);
  expect(half.writes[0].readings.map((reading) => reading.dimension)).toEqual(["length"]);

  const none = run([{ type: "ANALYSIS", group: "lengthBreadth", response: answered({}) }]);
  expect(none.writes).toEqual([]);
  expect(none.state.proposals.lengthBreadth).toBeUndefined();
  expect(none.state.status.lengthBreadth).toBe(GRID_UNREADABLE_STATUS);
});

test("an old server's 200 with available:false keeps the sentence that names the missing key", () => {
  const message = "Grid measurement is unavailable because no Gemini API key is configured.";
  const { state, writes } = run([
    { type: "ANALYSIS", group: "height", response: { available: false, status: "UNAVAILABLE", analysis: null, message } }
  ]);
  expect(writes).toEqual([]);
  expect(state.status.height).toBe(message);
});

test("the value written matches the two decimals the button prints and the box accepts", () => {
  expect(formatGridInches(3.4967)).toBe("3.50");
  expect(formatGridInches("2")).toBe("2.00");

  expect(formatGridInches(0.004)).toBeNull();
  expect(formatGridInches(0)).toBeNull();
  expect(formatGridInches(-1)).toBeNull();
  expect(formatGridInches(null)).toBeNull();
  expect(formatGridInches("about four inches")).toBeNull();
});

test("a failed read says WHICH failure it was, because they need different things done about them", () => {
  const answered = (status: number, detail: string) => new ApiError(status, detail, { detail });

  expect(gridFailureStatus(new TypeError("Failed to fetch"))).toContain("You are offline");

  const unconfigured =
    "Grid measurement is unavailable because no Gemini API key is configured. Measure the object and " +
    "type the value in, or ask whoever administers the server to add GEMINI_API_KEY in the Settings hub.";
  expect(gridFailureStatus(answered(503, unconfigured))).toBe(unconfigured);
  expect(gridFailureStatus(answered(413, "The image is larger than the 8 MB limit."))).toContain("8 MB");

  expect(gridFailureStatus(new LocalRefusalError("That file is empty."))).toContain("empty");
  expect(gridFailureStatus(new LocalRefusalError("That file is empty."))).not.toContain("You are offline");

  const bodyless = new ApiError(503, "The server refused the request (HTTP 503).", null);
  expect(gridFailureStatus(bodyless)).not.toContain("HTTP 503");
  expect(gridFailureStatus(bodyless)).not.toBe(GRID_FAILED_STATUS);
  expect(gridFailureStatus(bodyless)).toContain("an administrator can turn it on");

  const said = [
    gridFailureStatus(new TypeError("Failed to fetch")),
    gridFailureStatus(answered(503, unconfigured)),
    gridFailureStatus(answered(413, "The image is larger than the 8 MB limit.")),
    gridFailureStatus(new LocalRefusalError("That file is empty.")),
    gridFailureStatus(bodyless)
  ];
  expect(new Set(said).size).toBe(5);
});

test("the copy says the control needs a connection, in Android's words", () => {
  const android = readFileSync(ANDROID_MAIN, "utf8");
  for (const clause of [
    "Needs a connection",
    "you confirm before anything is filled"
  ]) {
    expect(android, `${clause} — has the handset's grid hint been reworded?`).toContain(clause);
    expect(GRID_SECTION_HINT).toContain(clause);
  }

  expect(GRID_SECTION_HINT).not.toContain("auto-fill");

  for (const hint of Object.values(GRID_GROUP_HINTS)) {
    expect(android, `${hint} — the two clients' grid hints have drifted`).toContain(hint);
    expect(hint).toContain("offers");
  }
});
