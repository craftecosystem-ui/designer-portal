import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import {
  clearReviewTrays,
  MAX_TRAY_NOTES,
  reviseBody
} from "@/lib/reviewAids";

const ROOT = join(__dirname, "..", "..");
const read = (path: string) => readFileSync(join(ROOT, path), "utf8");

test.describe("A19 / B2 / C16 — notes", () => {
  test("the approver's send-back carries the tray, or the single sentence as before", () => {
    const drafts = [{ id: "1", note: " Fix venue ", stageKey: "SETUP", fieldKey: "venue" }];
    expect(reviseBody(drafts, "", "SETUP")).toEqual({
      note: null,
      notes: [{ note: "Fix venue", stageKey: "SETUP", fieldKey: "venue" }]
    });
    expect(reviseBody([], "Redo stage 1", "SETUP")).toEqual({ note: "Redo stage 1", stageKey: "SETUP" });
  });

  test("signing out forgets every drafted tray", () => {
    const store = new Map<string, string>([
      ["dw_review_tray:inspect:u:w", "[]"],
      ["dw_review_tray:approve:u:x", "[]"],
      ["field_repo_preferences", "{}"]
    ]);
    const fake = {
      get length() {
        return store.size;
      },
      key: (index: number) => [...store.keys()][index] ?? null,
      removeItem: (key: string) => void store.delete(key)
    };
    const g = globalThis as unknown as { window?: unknown };
    const had = "window" in g;
    const previous = g.window;
    g.window = { localStorage: fake };
    try {
      clearReviewTrays();
    } finally {
      if (had) g.window = previous;
      else delete g.window;
    }
    expect([...store.keys()]).toEqual(["field_repo_preferences"]);
    expect(read("frontend/components/AuthProvider.tsx")).toContain("clearReviewTrays();");
  });

  test("the tray's cap is the server's batch cap", () => {
    const py = read("backend/app/schemas/design_workshop_review_loop.py");
    const match = py.match(/^MAX_BATCH_NOTES\s*=\s*(\d+)/m);
    expect(match).toBeTruthy();
    expect(MAX_TRAY_NOTES).toBe(Number(match![1]));
  });
});
