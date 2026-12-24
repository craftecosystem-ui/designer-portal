import { expect, test } from "@playwright/test";

import {
  AUTO_FILLABLE_FLAGS,
  faultRefuses,
  gatePhotograph,
  mediaQualityFlagRows,
  type CapturedFinding,
  type GateFault
} from "@/components/media/photoGate";
import {
  BLUR_VARIANCE_FLOOR,
  MIN_CONTRAST_STDDEV,
  type ImageMeasurement
} from "@/lib/imageQuality";

function goodPhotograph(overrides: Partial<ImageMeasurement> = {}): ImageMeasurement {
  return {
    width: 4000,
    height: 3000,
    blurScore: 900,
    contrast: 60,
    perceptualHash: "0".repeat(16),
    elapsedMs: 4,
    ...overrides
  };
}

test.describe("what the gate must NEVER refuse — the fail-open half", () => {
  test("a sharp photograph of a FLAT subject is admitted, though it scores below the blur floor", () => {
    const flat = goodPhotograph({ blurScore: 58, contrast: MIN_CONTRAST_STDDEV - 3 });
    expect(flat.blurScore).toBeLessThan(BLUR_VARIANCE_FLOOR);
    const verdict = gatePhotograph({ measurement: flat });
    expect(verdict.admitted).toBe(true);
    expect(verdict.faults).toEqual([]);
  });

  test("an unknown checksum is 'unknown' and never 'unique' — it raises nothing either way", () => {
    const verdict = gatePhotograph({
      measurement: goodPhotograph(),
      checksum: null,
      attached: [{ label: "IMG_0007.jpg", checksum: "sha256:abc" }]
    });
    expect(verdict.admitted).toBe(true);
    expect(verdict.faults).toEqual([]);
  });

  test("a NEAR duplicate is not a fault this gate raises at all — only the exact one closes the door", () => {
    const near: GateFault = { kind: "NEAR_DUPLICATE", flag: "DUPLICATE", severity: "LOW", message: "x" };
    expect(faultRefuses(near)).toBe(false);
    for (const kind of ["BLUR", "LOW_RESOLUTION", "EXACT_DUPLICATE"] as const) {
      expect(faultRefuses({ kind, flag: "BLUR", severity: "MEDIUM", message: "x" })).toBe(true);
    }
  });
});

test.describe("the write path into stage 21", () => {
  function finding(overrides: Partial<CapturedFinding> = {}): CapturedFinding {
    return {
      mediaId: "media-1",
      fileName: "IMG_1.jpg",
      flag: "DUPLICATE",
      severity: "LOW",
      note: "looks like the same shot",
      raisedAt: "2026-08-28T10:00:00.000Z",
      ...overrides
    };
  }

  test("only the flags this product MEASURES may ever be filled in by a machine", () => {
    expect([...AUTO_FILLABLE_FLAGS]).toEqual(["BLUR", "LOW_RESOLUTION", "DUPLICATE"]);
    const rows = mediaQualityFlagRows([
      finding({ flag: "MISSING_VIEW" }),
      finding({ flag: "OVEREXPOSED" as never }),
      finding()
    ]);
    expect(rows).toHaveLength(1);
    expect(rows[0].flag).toBe("DUPLICATE");
  });

  test("an auto-filled row says it was auto-filled, and names the file in its note", () => {
    const rows = mediaQualityFlagRows([finding()]);
    expect(rows[0]).toEqual({
      mediaId: "media-1",
      flag: "DUPLICATE",
      severity: "LOW",
      autoDetected: true,
      note: "IMG_1.jpg: looks like the same shot"
    });
  });

  test("one file and one flag make one row, however many times it is measured", () => {
    const rows = mediaQualityFlagRows([finding(), finding({ note: "measured again" })]);
    expect(rows).toHaveLength(1);
    expect(rows[0].note).toContain("measured again");
  });
});
