import { expect, test } from "@playwright/test";

import {
  emptyRosterFilters,
  rosterQueryParams,
  type RosterKind
} from "@/components/admin/rosterFilters";
import { buildQuery } from "@/lib/api";

const KINDS: RosterKind[] = ["access", "designer"];

test("the default state of either page asks the server the question it asked before req 30", () => {
  const ABSENT = [
    "roles",
    "status",
    "standing",
    "institutions",
    "dateField",
    "dateFrom",
    "dateTo",
    "sort",
    "dir",
    "activeOnly"
  ];
  for (const kind of KINDS) {
    const query = buildQuery({
      page: 1,
      pageSize: 20,
      ...rosterQueryParams(kind, emptyRosterFilters(kind))
    });
    expect(query, kind).toBe("?page=1&pageSize=20");
    for (const key of ABSENT) expect(query, kind + ": " + key).not.toContain(key);
  }
});
