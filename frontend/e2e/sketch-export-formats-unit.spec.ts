import { expect, test } from "@playwright/test";
import { FillRule, LineCap, LineJoin } from "@/lib/trace/engine/path";

import {
  VERB_CUBIC,
  VERB_LINE,
  VERB_QUAD,
  type FlatGeometry,
  type GeometryStyle,
  type SvgInput
} from "@/components/sketches/upload/geometryToSvg";
import { TRACE_LAYER_NAME, documentFrom } from "@/components/sketches/upload/geometryToDocument";
import {
  EXPORT_FORMATS,
  TRACE_SUFFIX,
  exportSvgFile,
  exportVectorFile,
  isExported
} from "@/components/sketches/upload/traceExport";

const STYLE: GeometryStyle = {
  stroke: 0xff112233,
  strokeWidth: 2.5,
  fill: 0x80445566,
  fillRule: "NONZERO",
  cap: "SQUARE",
  join: "BEVEL",
  miterLimit: 6,
  opacity: 0.5
};

function fixture(): SvgInput {
  const geometry: FlatGeometry = {
    coords: new Float32Array([0, 0, 10, 0, 0, 10, 5, 15, 10, 10, 0, 20, 3, 25, 7, 25, 10, 20]),
    verbs: new Uint8Array([VERB_LINE, VERB_QUAD, VERB_CUBIC]),
    verbStarts: new Uint32Array([0, 1, 2, 3]),
    coordStarts: new Uint32Array([0, 4, 10, 18]),
    closed: new Uint8Array([0, 1, 0]),
    styleTable: [STYLE],
    styleIndex: new Uint32Array([0, 0, 0])
  };
  return { geometry, width: 40, height: 30, background: null };
}

const NOTE = "Traced on the device from sheet.png by the Design & Prototype Workshop portal.";

test("the document rebuilt from the worker's arrays is the drawing the SVG writer sees", () => {
  const built = documentFrom(fixture());

  expect(built.document.width).toBe(40);
  expect(built.document.height).toBe(30);
  expect(built.document.layers).toHaveLength(1);
  expect(built.document.layers[0].name).toBe(TRACE_LAYER_NAME);

  const shapes = built.document.layers[0].shapes;
  expect(shapes).toHaveLength(3);
  expect(built.shapesWritten).toBe(3);
  expect(built.truncationNote).toBeNull();

  expect(shapes[0].path.start).toEqual({ x: 0, y: 0 });
  expect(shapes[0].path.segments).toEqual([{ kind: "line", to: { x: 10, y: 0 } }]);
  expect(shapes[0].path.closed).toBe(false);

  expect(shapes[1].path.start).toEqual({ x: 0, y: 10 });
  expect(shapes[1].path.segments).toEqual([
    { kind: "quad", c: { x: 5, y: 15 }, to: { x: 10, y: 10 } }
  ]);
  expect(shapes[1].path.closed).toBe(true);

  expect(shapes[2].path.segments).toEqual([
    { kind: "cubic", c1: { x: 3, y: 25 }, c2: { x: 7, y: 25 }, to: { x: 10, y: 20 } }
  ]);

  expect(shapes[0].style.fillRule).toBe(FillRule.NONZERO);
  expect(shapes[0].style.cap).toBe(LineCap.SQUARE);
  expect(shapes[0].style.join).toBe(LineJoin.BEVEL);
  expect(shapes[0].style.stroke).toBe(0xff112233);
  expect(shapes[0].style.fill).toBe(0x80445566);
  expect(shapes[0].style.strokeWidth).toBeCloseTo(2.5, 5);
  expect(shapes[0].style.miterLimit).toBeCloseTo(6, 5);
  expect(shapes[0].style.opacity).toBeCloseTo(0.5, 5);
});

test("each vector format produces a file its own reader would recognise", async () => {
  const input = fixture();

  const svg = exportSvgFile(input, "sheet.png", NOTE, { suffix: TRACE_SUFFIX });
  expect(svg.file.name).toBe("sheet-line-art.svg");
  expect(svg.file.type).toBe("image/svg+xml");

  for (const id of ["pdf", "eps", "dxf"] as const) {
    const entry = EXPORT_FORMATS.find((candidate) => candidate.id === id);
    expect(entry, `${id} is missing from EXPORT_FORMATS`).toBeDefined();

    const outcome = await exportVectorFile(id, input, "sheet.png", NOTE, { suffix: TRACE_SUFFIX });
    expect(isExported(outcome) ? "exported" : outcome.reason).toBe("exported");
    if (!isExported(outcome)) continue;

    expect(outcome.file.name).toBe(`sheet-line-art.${entry?.extension}`);
    expect(outcome.file.type).toBe(entry?.mime);
    expect(outcome.note).toBeNull();
    expect(outcome.file.size).toBeGreaterThan(0);

    const text = await outcome.file.text();
    if (id === "pdf") {
      expect(text.startsWith("%PDF-1.4")).toBe(true);
      expect(text).toContain("%%EOF");
      expect(text).toContain("/MediaBox [0 0 40 30]");
      expect(text).toContain("0 0 m");
      expect(text).toContain("10 0 l");
    } else if (id === "eps") {
      expect(text.startsWith("%!PS-Adobe-3.0 EPSF-3.0")).toBe(true);
      expect(text).toContain("%%BoundingBox: 0 0 40 30");
      expect(text).toContain("0 0 moveto");
      expect(text).toContain("10 0 lineto");
      expect(text).toContain("showpage");
    } else {
      expect(text.startsWith("0\r\nSECTION")).toBe(true);
      expect(text).toContain("AC1009");
      expect(text).toContain("LINE_ART");
      expect(text).toContain("POLYLINE");
      expect(text).toContain("VERTEX");
      expect(text.trimEnd().endsWith("EOF")).toBe(true);
    }
  }
});
