import { expect, test } from "@playwright/test";

import { moveIndex } from "@/components/hooks/useDragReorder";

const ROWS = ["a", "b", "c", "d", "e"] as const;

test("every in-range destination lands the row exactly there — the announcement says so out loud", () => {
  for (let from = 0; from < ROWS.length; from += 1) {
    for (let to = 0; to < ROWS.length; to += 1) {
      const moved = ROWS[from];
      const next = moveIndex(ROWS, from, to);
      expect(next.indexOf(moved), `moving ${moved} from ${from} to ${to} must land it at ${to}`).toBe(to);
      expect(
        [...next].sort(),
        `and must neither lose nor duplicate a row (${from} → ${to})`
      ).toEqual([...ROWS].sort());
    }
  }
});

test("it reorders whatever it is given, not only strings", () => {
  const sections = [{ key: "intro" }, { key: "" }, { key: "looms" }];
  const next = moveIndex(sections, 2, 0);

  expect(next.map((section) => section.key), "the objects move, they are not rebuilt").toEqual([
    "looms",
    "intro",
    ""
  ]);
  expect(next[0], "and they are the SAME objects — a copy would drop every unsaved edit on them").toBe(sections[2]);
});
