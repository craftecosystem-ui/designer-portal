import { expect, test } from "@playwright/test";

import {
  ACCESS_DATE_FIELDS,
  ADMIT_ROLE_DEFAULT,
  INSTITUTION_NONE,
  ROLE_NEVER_SIGNED_IN,
  dateFieldOptions,
  emptyRosterFilters,
  rosterFiltersFromSearchParams,
  rosterLinkParams,
  rosterQueryParams,
  type RosterFilters,
  type RosterKind
} from "@/components/admin/rosterFilters";
import { buildQuery } from "@/lib/api";

const KINDS: RosterKind[] = ["access", "designer"];

test("one date range per request, over one named column", () => {
  for (const kind of KINDS) {
    const fields = dateFieldOptions(kind).map((option) => option.value);
    expect(fields.length).toBeGreaterThan(0);
    expect(fields[0]).toBe("added");
  }
  expect(dateFieldOptions("access").map((option) => option.value)).toEqual([...ACCESS_DATE_FIELDS]);
  const params = rosterQueryParams("access", {
    ...emptyRosterFilters("access"),
    dateField: "requested",
    range: "30d"
  });
  expect(Object.keys(params).filter((key) => key.startsWith("date"))).toEqual([
    "dateField",
    "dateFrom",
    "dateTo"
  ]);
  expect(params.dateField).toBe("requested");
});

function roundTrip(kind: RosterKind, filters: RosterFilters): RosterFilters {
  const params = new URLSearchParams();
  Object.entries(rosterLinkParams(kind, filters)).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") params.set(key, String(value));
  });
  return rosterFiltersFromSearchParams(kind, params);
}

test("a filtered roster survives a paste into another admin's browser", () => {
  const access: RosterFilters = {
    ...emptyRosterFilters("access"),
    search: "ravi",
    status: ["PENDING", "SUSPENDED"],
    roles: ["ADMIN", ADMIT_ROLE_DEFAULT],
    dateField: "requested",
    range: "custom",
    from: "2026-07-01",
    to: "2026-07-31",
    sort: "requested",
    dir: "asc"
  };
  expect(roundTrip("access", access)).toEqual(access);

  const designer: RosterFilters = {
    ...emptyRosterFilters("designer"),
    search: "bagru",
    standing: "suspended",
    roles: ["DESIGNER", ROLE_NEVER_SIGNED_IN],
    institutions: ["NID", INSTITUTION_NONE],
    dateField: "firstSeen",
    range: "90d",
    sort: "institution",
    dir: "asc"
  };
  expect(roundTrip("designer", designer)).toEqual(designer);
});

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
