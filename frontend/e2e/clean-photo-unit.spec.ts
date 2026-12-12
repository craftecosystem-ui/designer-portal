import { expect, test } from "@playwright/test";

import {
  CLEANED_PHOTO_MIME,
  cleanPhotoDerivation,
  cleanedCopyUpload
} from "@/lib/cleanPhoto";
import type { CleanPhotoReport } from "@/lib/cleanPhotoEngine";
import type { MediaFile } from "@/lib/types";

const REPORT: CleanPhotoReport = {
  method: "CLEAN_PHOTO",
  engineVersion: "1.1.0",
  params: {
    mode: "AUTO",
    strength: 1,
    deblock: true,
    evenLighting: false,
    appliedMode: "BILATERAL",
    effectiveSigma: 11.84
  },
  sigmaY_before: 11.84,
  sigmaY_after: 3.12,
  sigmaCb: 4.2,
  sigmaCr: 3.9,
  blockiness: 1.42,
  deblocked: true,
  flattened: false,
  width: 4000,
  height: 3000
};

const ORIGINAL: MediaFile = {
  id: "orig-1",
  originalFilename: "DesignWorkshop_Product_2026-06-22_1043_Photo_03.jpg",
  mediaType: "IMAGE",
  mimeType: "image/jpeg",
  sizeBytes: 1000,
  objectKey: "media/u/abc/x.jpg",
  url: "https://bucket.example/x.jpg",
  caption: "  Indigo saree  ",
  linkedRecordType: "product",
  linkedRecordId: "prod-9",
  designWorkshopId: "dw-2",
  recordedAt: "2026-06-22T05:13:00Z",
  recordedTimezone: "Asia/Kolkata",
  status: "APPROVED",
  createdAt: "2026-06-22T05:20:00Z",
  derivedFromId: null,
  derivedCopyIds: []
};

test("Save uploads a new JPEG that points at the original and carries the provenance", async () => {
  const blob = new Blob([new Uint8Array([0xff, 0xd8])], { type: "image/jpeg" });
  const upload = cleanedCopyUpload(ORIGINAL, { blob, report: REPORT }, new Date("2026-12-11T08:00:00Z"));
  expect(upload.derivedFromId).toBe("orig-1");
  expect(upload.derivation).toEqual(REPORT);
  expect(JSON.parse(JSON.stringify(upload.derivation))).toEqual(REPORT);
  expect(upload.file.type).toBe(CLEANED_PHOTO_MIME);
  expect(upload.file.name).toBe("DesignWorkshop_Product_2026-06-22_1043_Cleaned-Photo.jpg");
  expect(new Uint8Array(await upload.file.arrayBuffer())).toEqual(new Uint8Array([0xff, 0xd8]));
  expect(upload.linkedRecordType).toBe("product");
  expect(upload.linkedRecordId).toBe("prod-9");
  expect(upload.designWorkshopId).toBe("dw-2");
  expect(upload.caption).toBe("Indigo saree");
  expect(upload.recordedAt).toBe("2026-06-22T05:13:00Z");
  expect(cleanPhotoDerivation(REPORT).params).not.toBe(REPORT.params);
});

test("a learned clean keeps its model record in the copy's provenance settings", () => {
  const record = { method: "NAFNET_SIDD_WIDTH32", modelId: "nafnet-sidd-width32-opset17", sha256: "ab".repeat(32) };
  const learned = cleanPhotoDerivation({ ...REPORT, learnedDenoise: record });
  expect((learned.params as Record<string, unknown>).learnedDenoise).toEqual(record);
  expect(learned).not.toHaveProperty("learnedDenoise");
  expect(cleanPhotoDerivation(REPORT).params).not.toHaveProperty("learnedDenoise");
});
