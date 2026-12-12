import { expect, test } from "@playwright/test";
import {
  VERB_CUBIC,
  VERB_LINE,
  VERB_QUAD,
  buildSvg,
  shapePathData,
  type FlatGeometry,
  type GeometryStyle
} from "@/components/sketches/upload/geometryToSvg";

const BLACK_STROKE: GeometryStyle = {
  stroke: 0xff000000,
  strokeWidth: 1.5,
  fill: null,
  fillRule: "EVENODD",
  cap: "ROUND",
  join: "ROUND",
  miterLimit: 4,
  opacity: 1
};

function geometryOf(options: {
  coords: number[];
  verbs: number[];
  closed: number;
  styles?: readonly GeometryStyle[];
}): FlatGeometry {
  return {
    coords: new Float32Array(options.coords),
    verbs: new Uint8Array(options.verbs),
    verbStarts: new Uint32Array([0, options.verbs.length]),
    coordStarts: new Uint32Array([0, options.coords.length]),
    closed: new Uint8Array([options.closed]),
    styleTable: options.styles ?? [BLACK_STROKE],
    styleIndex: new Uint32Array([0])
  };
}

test("a shape's path data follows the verbs and their coordinate counts", () => {
  const geometry = geometryOf({
    coords: [0, 0, 10, 0, 20, 5, 30, 0, 40, 10, 50, 10, 60, 0],
    verbs: [VERB_LINE, VERB_QUAD, VERB_CUBIC],
    closed: 0
  });
  expect(shapePathData(geometry, 0, 2)).toBe("M0 0 L10 0 Q20 5 30 0 C40 10 50 10 60 0");
});

test("buildSvg writes a well-formed document with the background it was given", () => {
  const geometry = geometryOf({ coords: [0, 0, 10, 10], verbs: [VERB_LINE], closed: 0 });
  const opaque = buildSvg({ geometry, width: 100, height: 50, background: 0xffffffff });
  expect(opaque.svg).toContain('<?xml version="1.0" encoding="UTF-8"?>');
  expect(opaque.svg).toContain('viewBox="0 0 100 50"');
  expect(opaque.svg).toContain('<rect x="0" y="0" width="100" height="50" fill="#ffffff"/>');
  expect(opaque.svg).toContain('stroke="#000000"');
  expect(opaque.svg.trimEnd().endsWith("</svg>")).toBe(true);
  expect(opaque.shapesWritten).toBe(1);
  expect(opaque.truncationNote).toBeNull();

  const transparent = buildSvg({ geometry, width: 100, height: 50, background: null });
  expect(transparent.svg).not.toContain("<rect");
});

test("nothing identifying is written into the file, and a provenance note cannot malform it", () => {
  const geometry = geometryOf({ coords: [0, 0, 1, 1], verbs: [VERB_LINE], closed: 0 });
  const result = buildSvg(
    { geometry, width: 10, height: 10, background: null },
    { provenanceNote: "Traced on the device -- from sketch.jpg --- by the portal" }
  );
  const body = /<!--([\s\S]*?)-->/.exec(result.svg)?.[1];
  expect(body, "the provenance note should be written as an XML comment").toBeTruthy();
  expect(body).not.toContain("--");
  expect(body).toContain("Traced on the device");

  expect(result.svg).not.toMatch(/aadhaar|pehchan|latitude|longitude/i);
});
