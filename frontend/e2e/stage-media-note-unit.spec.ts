import { expect, test } from "@playwright/test";

import { MEASUREMENT_GRID_PURPOSE } from "@/components/media/GridMeasurement";
import {
  MEDIA_NOTE_GRID_PURPOSE,
  composePointerNote,
  countableMediaRows,
  mediaNoteBreakdown,
  stripPointerNote,
  type MediaNoteRow
} from "@/components/designworkshop/mediaNoteGrammar";

function row(mediaType: string, extra: Partial<MediaNoteRow> = {}): MediaNoteRow {
  return { mediaType, originalFilename: `${mediaType.toLowerCase()}.bin`, ...extra };
}

test("a measurement-grid frame is neither counted nor offered, under the one shared spelling", () => {
  expect(MEDIA_NOTE_GRID_PURPOSE).toBe(MEASUREMENT_GRID_PURPOSE);

  const grid = row("IMAGE", { extraMetadata: { purpose: MEASUREMENT_GRID_PURPOSE } });
  const rows = [row("IMAGE"), grid];
  expect(mediaNoteBreakdown(rows)).toBe("1 photograph");
  expect(countableMediaRows(rows)).toHaveLength(1);
  expect(countableMediaRows([row("IMAGE", { extraMetadata: "MEASUREMENT_GRID" })])).toHaveLength(1);
  expect(countableMediaRows([row("IMAGE", { extraMetadata: { purpose: "PORTRAIT" } })])).toHaveLength(1);
});

test("a designer's own prose is not mistaken for a clause the control wrote", () => {
  const prose = "See in particular: the audio, though the video is longer. Ask the researcher.";
  expect(stripPointerNote(prose)).toBe(prose);
  expect(composePointerNote({ subject: "artisan", base: "", rows: [row("AUDIO")] })).toBe(
    "Of the media attached to the artisan record, see: 1 audio note."
  );
});
