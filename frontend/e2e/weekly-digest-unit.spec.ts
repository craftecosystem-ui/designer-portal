import { expect, test } from "@playwright/test";

import {
  DIGEST_PREFERENCE_PATH,
  digestHref,
  digestPath,
  sectionRows,
  type Digest
} from "@/lib/weeklyDigest";

test("the routes are the shared contract", () => {
  expect(DIGEST_PREFERENCE_PATH).toBe("/notifications/digest");
  expect(digestPath("c1")).toBe("/notifications/digests/c1");
  expect(digestHref("c1")).toBe("/digest/c1");
});

const DIGEST: Digest = {
  id: "d1",
  weekStart: "2026-10-19",
  generatedAt: "2026-10-19T02:30:00+00:00",
  sections: [
    {
      key: "waiting",
      label: "Waiting for you",
      total: 4,
      lines: [
        { key: "approvals", label: "Reports to approve", count: 3, link: "/design-workshop-approvals" },
        { key: "toHandOn", label: "Approved, to hand on", count: 0, link: "/design-workshop-approvals?state=approved" },
        { key: "evil", label: "Off site", count: 1, link: "https://example.org" }
      ],
      items: Array.from({ length: 7 }, (_, n) => ({ title: `W${n}`, link: `/design-workshops/w${n}`, since: null }))
    },
    { key: "overdue", label: "Overdue", total: 2, lines: [], items: [] },
    { key: "new", label: "New this week", total: 11, lines: [] }
  ],
  coverage: { label: "Reports in", value: 41, of: 58, percent: 71, scope: "Every workshop" }
};

test("lines with a zero count and off-site links are hidden; at most five items", () => {
  const rows = sectionRows(DIGEST.sections[0]);
  expect(rows.lines.map((line) => line.key)).toEqual(["approvals"]);
  expect(rows.items).toHaveLength(5);
  expect(sectionRows(DIGEST.sections[2]).items).toEqual([]);
});
