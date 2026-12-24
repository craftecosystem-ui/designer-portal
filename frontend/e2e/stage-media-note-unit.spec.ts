import { expect, test } from "@playwright/test";

import {
  composePointerNote,
  stripPointerNote,
  type MediaNoteRow
} from "@/components/designworkshop/mediaNoteGrammar";

function row(mediaType: string, extra: Partial<MediaNoteRow> = {}): MediaNoteRow {
  return { mediaType, originalFilename: `${mediaType.toLowerCase()}.bin`, ...extra };
}

test("a designer's own prose is not mistaken for a clause the control wrote", () => {
  const prose = "See in particular: the audio, though the video is longer. Ask the researcher.";
  expect(stripPointerNote(prose)).toBe(prose);
  expect(composePointerNote({ subject: "artisan", base: "", rows: [row("AUDIO")] })).toBe(
    "Of the media attached to the artisan record, see: 1 audio note."
  );
});
