import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { sliceStageBlocks, spliceStageBlocks, stageBlockRange } from "@/components/designworkshop/report/stageSlice";

type Block = { type: string; level?: number; runs?: Array<{ text: string }> };

const vectors = JSON.parse(
  readFileSync(join(__dirname, "..", "..", "shared", "report-parity", "stage-slice-vectors.json"), "utf8")
) as {
  range: Array<{ name: string; blocks: string[]; title: string; expected: [number, number] | null }>;
  splice: Array<{ name: string; base: string[]; live: string[]; title: string; expected: string[] | null }>;
};

function block(spec: string): Block {
  const heading = /^H(\d):(.*)$/.exec(spec);
  if (heading) return { type: "HEADING", level: Number(heading[1]), runs: [{ text: heading[2] }] };
  if (spec === "COVER") return { type: "COVER" };
  return { type: "PARAGRAPH", runs: [{ text: spec }] };
}

function spec(b: Block): string {
  if (b.type === "HEADING") return `H${b.level}:${b.runs?.[0]?.text ?? ""}`;
  if (b.type === "COVER") return "COVER";
  return b.runs?.[0]?.text ?? "";
}

test.describe("stageBlockRange / sliceStageBlocks", () => {
  for (const vector of vectors.range) {
    test(vector.name, () => {
      const blocks = vector.blocks.map(block);
      expect(stageBlockRange(blocks, vector.title)).toEqual(vector.expected);
      const slice = sliceStageBlocks(blocks, vector.title);
      expect(slice === null ? null : slice.map(spec)).toEqual(
        vector.expected === null ? null : vector.blocks.slice(vector.expected[0], vector.expected[1])
      );
    });
  }
});

test.describe("spliceStageBlocks", () => {
  for (const vector of vectors.splice) {
    test(vector.name, () => {
      const out = spliceStageBlocks(vector.base.map(block), vector.live.map(block), vector.title);
      expect(out === null ? null : out.map(spec)).toEqual(vector.expected);
    });
  }
});
