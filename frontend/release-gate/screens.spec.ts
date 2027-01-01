import { test } from "./gate";
import { everyScreen, firstOf, flag, listFlows, listOf, type Flow, type Params, type Portal, type Read, type Resolvers, type Switch } from "./screens";

const COMPUTED_STAGES = new Set(["WORKSHOP_PLAN_PARTICIPANTS_OPENING", "MARKET_SURVEY_CAPTURE", "INSPECTION_CLOSING"]);

const first =
  (path: string, key = "id", field = "id") =>
  async (read: Read): Promise<Params | null> => {
    const value = firstOf(await read(path), field);
    return value ? { [key]: value } : null;
  };

async function firstAnswering(read: Read, paths: string[]): Promise<string | null> {
  for (const path of paths) {
    const value = firstOf(await read(path));
    if (value) return value;
  }
  return null;
}

const RESOLVERS: Resolvers = {
  "/digest/[id]": async (read) => {
    const link = listOf(await read("/api/notifications?limit=100"))
      .map((item) => String(item.link ?? ""))
      .find((path) => /^\/digest\/[^/?#]+/.test(path));
    return link ? { id: decodeURIComponent(link.split("/")[2].split(/[?#]/)[0]) } : null;
  },
  "/remote/[type]/[id]": async (read) => {
    for (const word of ["craft", "artisan", "weaving"]) {
      const body = (await read(`/api/search/unified?q=${word}&scope=all&limit=5&page=1`)) as {
        groups?: { items?: { local?: boolean; href?: string }[] }[];
      };
      const hit = (body.groups ?? []).flatMap((group) => group.items ?? []).find((item) => item.local === false && item.href?.startsWith("/remote/"));
      if (hit?.href) {
        const [, , type, id] = hit.href.split(/[?#]/)[0].split("/");
        return { type: decodeURIComponent(type), id: decodeURIComponent(id) };
      }
    }
    return null;
  },
  "/artisans/[id]": first("/api/artisans?page=1&pageSize=1"),
  "/products/[id]": first("/api/products?page=1&pageSize=1"),
  "/tools/[id]": first("/api/tools?page=1&pageSize=1"),
  "/processes/[id]": first("/api/processes?page=1&pageSize=1"),
  "/crafts/[id]": first("/api/crafts?page=1&pageSize=1"),
  "/workshops/[id]": first("/api/workshops?page=1&pageSize=1"),
  "/media/[id]": first("/api/media?page=1&pageSize=1"),
  "/transcribe-recordings/[id]": first("/api/transcribe-recordings?show=all&page=1&pageSize=1"),
  "/data/go/open/[kind]/[id]": async (read) => {
    const id = firstOf(await read("/api/artisans?page=1&pageSize=1"));
    return id ? { kind: "artisan", id } : null;
  },
  "/data/go/media/[id]/download": async (read) => {
    for (const item of listOf(await read("/api/media?page=1&pageSize=5"))) {
      const id = String(item.id ?? "");
      if (!id) continue;
      const ready = await read(`/api/data/go/media/${encodeURIComponent(id)}/download?as=json`).then(
        () => true,
        () => false
      );
      if (ready) return { id };
    }
    return null;
  },
  "/data/go/transcript/[id]/[format]": async (read) => {
    const id = firstOf(await read("/api/data/transcripts?limit=1"), "mediaId");
    if (!id) return null;
    await read(`/api/data/go/transcript/${encodeURIComponent(id)}/docx`);
    return { id, format: "docx" };
  },
  "/data/report-schedules/[id]": async (read) => {
    const sent = listOf(await read("/api/data/report/schedules")).find((item) => item.lastFile);
    return sent ? { id: String(sent.id) } : null;
  },
  "/questionnaires/[id]": first("/api/questionnaires?page=1&pageSize=1"),
  "/questionnaire/sessions/[id]": async (read) => {
    const me = (await read("/api/auth/me")) as { id?: string };
    const free = listOf(await read("/api/questionnaire/sessions?limit=50")).find(
      (item) => !(Array.isArray(item.researchers) ? item.researchers : []).some((r) => (r as { userId?: string }).userId === me.id)
    );
    return free ? { id: String(free.id) } : null;
  },
  "/questionnaire/consolidated/[artisanId]": first("/api/artisans?page=1&pageSize=1", "artisanId"),
  "/design-workshops/[id]": first("/api/design-workshops?page=1&pageSize=1"),
  "/design-workshops/[id]/stages/[stageKey]": async (read) => {
    const id = await firstAnswering(read, ["/api/design-workshops?statusFilter=APPROVED&page=1&pageSize=1", "/api/design-workshops?page=1&pageSize=1"]);
    const schema = (await read("/api/design-workshops/schema")) as { stages?: { key?: string }[] };
    const stageKey = (schema.stages ?? []).map((stage) => stage.key ?? "").find((key) => key && !COMPUTED_STAGES.has(key));
    return id && stageKey ? { id, stageKey } : null;
  },
  "/design-workshop-approvals/[id]": async (read) => {
    const id = await firstAnswering(read, [
      "/api/design-workshop-approvals?state=awaiting&page=1&pageSize=1",
      "/api/design-workshop-approvals?state=approved&page=1&pageSize=1"
    ]);
    return id ? { id } : null;
  },
  "/design-workshop-inspections/[id]": first("/api/design-workshop-inspections?page=1&pageSize=1"),
  "/designers/[userId]/profile": async (read) => {
    const profiled = listOf(await read("/api/designers/directory")).find((item) => item.hasProfile === true);
    return profiled ? { userId: String(profiled.id) } : null;
  },
  "/officers/monitored/[id]": first("/api/design-workshop-oversight/assigned?page=1&pageSize=1"),
  "/admin/duplicates/[id]": first("/api/artisan-duplicates?status=OPEN&kind=WITHIN&page=1&pageSize=1"),
  "/ask/[id]": first("/api/archive/answers?limit=1"),
  "/themes/[id]": first("/api/themes/codebooks")
};

RESOLVERS["/questionnaire/interviews/[id]"] = RESOLVERS["/questionnaire/sessions/[id]"];

const NOT_OPENED: Record<string, string> = {
  "/report-share/[token]": "every open of a shared report adds a view its owner sees"
};

const ARCHIVE: Switch = {
  name: "archive",
  on: (read) =>
    read("/api/archive/answers?limit=1").then(
      () => true,
      (error: unknown) => !String(error).includes("answered 404")
    )
};

const SWITCHES: Record<string, Switch> = {
  "/ministry-exports": flag("ministryExports"),
  "/ask": ARCHIVE,
  "/ask/[id]": ARCHIVE
};

const FLOWS: Flow[] = [
  { list: "/artisans", record: "/artisans/[id]" },
  { list: "/products", record: "/products/[id]" },
  { list: "/tools", record: "/tools/[id]" },
  { list: "/processes", record: "/processes/[id]" },
  { list: "/crafts", record: "/crafts/[id]" },
  { list: "/workshops", record: "/workshops/[id]" },
  { list: "/media", record: "/media/[id]" },
  { list: "/questionnaires", record: "/questionnaires/[id]" },
  { list: "/design-workshops", record: "/design-workshops/[id]" }
];

const PORTAL: Portal = { resolvers: RESOLVERS, flows: FLOWS, notOpened: NOT_OPENED, switches: SWITCHES };

test.use({ trace: "off" });

test("every screen at four widths", async ({ page, gate }) => {
  test.setTimeout(100 * 60_000);
  await everyScreen(page, gate, PORTAL);
});

test("a record opened from its list survives back, forward, reload and a deep link", async ({ page, gate }) => {
  test.setTimeout(30 * 60_000);
  await listFlows(page, gate, PORTAL);
});
