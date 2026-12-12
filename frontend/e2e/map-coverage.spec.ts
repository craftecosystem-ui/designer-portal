import { expect, test, type Page } from "@playwright/test";

import { presentSessionCookies } from "./support/fakeSessionCookie";

const API = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

const BARMER = {
  stateLgd: 8,
  districtLgd: 90,
  state: "Rajasthan",
  district: "Barmer",
  polygon: "OWN",
  parentLgd: null,
  counts: { designWorkshops: 2, plannedWorkshops: 3, workshops: 1, artisans: 14, crafts: 2, products: 5, tools: 3, media: 40 },
  peer: null,
  craftCodes: ["ajrakh"],
  clusters: ["Barmer Ajrakh"]
};

function coverage(scheme: string[]) {
  const units = scheme.length ? [{ ...BARMER, counts: { ...BARMER.counts, designWorkshops: 1 } }] : [BARMER];
  return {
    asOf: "2026-10-18T00:00:00Z",
    register: { lgdAsOf: "2026-10-18", listVersion: 1, districtCount: 795, stateCount: 36 },
    boundaries: { shapesVersion: "x", depiction: "Survey of India" },
    filters: { level: "DISTRICT", craftCode: [], scheme, fy: [], stateLgd: null },
    catalogue: {
      crafts: [
        { code: "ajrakh", name: "Ajrakh" },
        { code: "bagru", name: "Bagru" }
      ],
      schemes: [
        { value: "DESIGN_PROTOTYPE_DEVELOPMENT", label: "Design & Prototype Development" },
        { value: "SKILL_UPGRADATION", label: "Skill Upgradation" }
      ],
      years: [{ fy: 2025, label: "2025-26" }]
    },
    units,
    markers: [
      {
        kind: "DESIGN_WORKSHOP", id: "dw1", title: "Ajrakh motifs", clusterName: "Barmer Ajrakh", craftCode: "ajrakh",
        stateLgd: 8, districtLgd: 90, lon: 71.4, lat: 25.75, precision: "DISTRICT_CENTROID", href: "/design-workshops/dw1"
      }
    ],
    markersTruncated: false,
    gaps: {
      craftsNeverDocumented: [{ code: "bagru", name: "Bagru" }],
      districtsWithoutWorkshop: {
        count: 794,
        byState: [{ stateLgd: 8, state: "Rajasthan", total: 41, without: [{ lgd: 91, name: "Jaisalmer" }] }]
      },
      statesWithoutWorkshop: [{ lgd: 24, name: "Gujarat" }]
    },
    unmatched: { count: 3, sample: [{ model: "DesignWorkshop", rawState: "Rajastan", rawDistrict: "Barmer", rows: 3 }] },
    peer: { status: "OFF", asOf: null },
    truncated: false
  };
}

async function stub(page: Page, options: { dark?: boolean } = {}) {
  const requests: string[] = [];
  const aliases: unknown[] = [];
  let unmatched = [
    { model: "DesignWorkshop", rawState: "Rajastan", rawDistrict: "Barmer", rows: 3, suggestion: null }
  ];
  await presentSessionCookies(page.context(), "e2e-coverage-fixture");
  await page.addInitScript((theme) => {
    window.localStorage.setItem("field_repo_token", "e2e-coverage-fixture");
    window.localStorage.setItem(
      "field_repo_preferences",
      JSON.stringify({ theme, reducedMotion: true, largerText: false, highContrast: false })
    );
  }, options.dark ? "dark" : "light");
  await page.route((url) => url.href.startsWith(API), (route) =>
    route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not Found" }) })
  );
  await page.route(/\/me$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: "u-ministry", email: "ministry@example.org", name: "Ministry Admin", role: "MINISTRY_ADMIN",
        isActive: true, mustChangePassword: false, twoFactorEnabled: false, usageConsentAt: "2026-01-01T00:00:00Z"
      })
    })
  );
  await page.route(/\/preferences\/me$/, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({}) })
  );
  await page.route(/\/ministry-dashboard\/entitlements$/, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ beneficiaries: true, coverageMap: true }) })
  );
  await page.route(/\/cross-portal\/status$/, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ enabled: false, coverageEnabled: false }) })
  );
  await page.route(/\/map\/coverage\/units\/.*/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        unit: BARMER,
        buckets: {
          designWorkshops: {
            total: 2,
            items: [
              { id: "dw1", title: "Ajrakh motifs", href: "/design-workshops/dw1", craftCode: "ajrakh", fy: 2025 },
              { id: "dw2", title: "Natural dyes", href: "/design-workshops/dw2", craftCode: "ajrakh", fy: 2025 }
            ],
            nextCursor: null
          }
        },
        peerHref: null
      })
    })
  );
  await page.route(/\/map\/coverage\/unmatched$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        items: unmatched,
        total: unmatched.length,
        register: {
          states: [{ lgd: 8, name: "Rajasthan" }],
          districts: [{ lgd: 90, stateLgd: 8, name: "Barmer" }]
        }
      })
    })
  );
  await page.route(/\/map\/coverage\/aliases$/, async (route) => {
    aliases.push(route.request().postDataJSON());
    unmatched = [];
    await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify({ id: "a1" }) });
  });
  await page.route(/\/map\/coverage(\?.*)?$/, (route) => {
    const url = new URL(route.request().url());
    requests.push(url.search);
    const body = coverage(url.searchParams.getAll("scheme"));
    if (!unmatched.length) body.unmatched = { count: 0, sample: [] };
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });
  return { requests, aliases };
}

test("an admin maps an unmatched place and it leaves the list", async ({ page }) => {
  const { aliases } = await stub(page);
  await page.goto("/map?view=coverage");
  const row = page.getByTestId("unmatched-row").first();
  await expect(row).toContainText("Barmer, Rajastan");
  await row.getByRole("button", { name: "State" }).click();
  await page.getByRole("option", { name: "Rajasthan" }).click();
  await row.getByRole("button", { name: "Map" }).click();
  await expect.poll(() => aliases.length).toBe(1);
  expect(aliases[0]).toMatchObject({ rawState: "Rajastan", rawDistrict: "Barmer", stateLgd: 8 });
  await expect(page.getByTestId("unmatched-row")).toHaveCount(0);
});
