import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";

export type OutcomeCheckpoint = "MONTH_3" | "MONTH_6" | "MONTH_12";
export type OutcomeStatus = "DUE" | "RECORDED" | "UNREACHABLE";
export type OutcomeEventKind = "EXHIBITION" | "FAIR";
type Money = string | number | null;

export const OUTCOME_MEDIA_LINK = "dwOutcome";
export const OVERDUE_AFTER_DAYS = 14;

export type OutcomePrototype = { id?: string; stageEntryId: string | null; name: string; adopted: boolean; unitsMade: number | null };
export type OutcomeEvent = {
  id?: string;
  kind: OutcomeEventKind;
  name: string;
  place: string | null;
  startsOn: string | null;
  endsOn: string | null;
  ordersCount: number | null;
  salesValue: Money;
};
export type OutcomeIncome = {
  id?: string;
  artisanId: string | null;
  artisanName: string;
  monthlyIncomeBefore: Money;
  monthlyIncomeNow: Money;
  note: string | null;
};

export type OutcomeFollowUp = {
  id: string;
  checkpoint: OutcomeCheckpoint;
  label: string;
  dueOn: string;
  status: OutcomeStatus;
  prototypeAdopted: boolean | null;
  unitsMade: number | null;
  ordersCount: number | null;
  ordersValue: Money;
  notes: string | null;
  recordedAt: string | null;
  recordedByName: string | null;
  version: number;
  prototypes: OutcomePrototype[];
  events: OutcomeEvent[];
  incomes: OutcomeIncome[];
};

export type ReportFollowUp = {
  product: string;
  intervalLabel: string;
  checkpoint: OutcomeCheckpoint | null;
  followUpDate: string | null;
  adoptionLabel: string;
  unitsProduced: number | null;
  unitsSold: number | null;
  revenue: Money;
  ordersReceived: number | null;
};

export type WorkshopOutcomes = {
  workshopId: string;
  workshopTitle: string;
  closesOn: string | null;
  followUps: OutcomeFollowUp[];
  fromReport: ReportFollowUp[];
  prototypeOptions: { stageEntryId: string; code: string; name: string }[];
  artisanOptions: { artisanId: string | null; artisanName: string }[];
  canRecord: boolean;
  readOnlyReason: string | null;
};

export type OutcomeForm = {
  prototypeAdopted: boolean;
  prototypes: OutcomePrototype[];
  unitsMade: string;
  ordersCount: string;
  ordersValue: string;
  events: OutcomeEvent[];
  incomes: OutcomeIncome[];
  notes: string;
};

export function fetchOutcomes(workshopId: string) {
  return apiFetch<WorkshopOutcomes>(`/design-workshops/${workshopId}/outcomes`);
}

export function saveOutcome(workshopId: string, checkpoint: OutcomeCheckpoint, body: Record<string, unknown>) {
  return apiFetch<OutcomeFollowUp>(`/design-workshops/${workshopId}/outcomes/${checkpoint}`, {
    method: "PUT",
    body: JSON.stringify(body)
  });
}

export function fileOutcomePhotos(workshopId: string, checkpoint: OutcomeCheckpoint, mediaIds: string[]) {
  return apiFetch<{ followUpId: string; filed: number }>(`/design-workshops/${workshopId}/outcomes/${checkpoint}/photos`, {
    method: "POST",
    body: JSON.stringify({ mediaIds })
  });
}

function dayNumber(iso: string): number {
  return Math.floor(Date.parse(`${iso.slice(0, 10)}T00:00:00Z`) / 86_400_000);
}

export type OutcomeStanding = "upcoming" | "due" | "overdue" | "recorded" | "unreachable";

export const STANDING_LABELS: Record<OutcomeStanding, string> = {
  upcoming: "Upcoming",
  due: "Due",
  overdue: "Overdue",
  recorded: "Recorded",
  unreachable: "Couldn't reach"
};

export function standingOf(followUp: OutcomeFollowUp, todayIso: string): OutcomeStanding {
  if (followUp.status === "RECORDED") return "recorded";
  if (followUp.status === "UNREACHABLE") return "unreachable";
  const late = dayNumber(todayIso) - dayNumber(followUp.dueOn);
  if (late < 0) return "upcoming";
  return late > OVERDUE_AFTER_DAYS ? "overdue" : "due";
}

export function defaultCheckpoint(followUps: OutcomeFollowUp[], todayIso: string): OutcomeCheckpoint {
  const open = followUps.filter((f) => f.status === "DUE");
  const owed = open.find((f) => standingOf(f, todayIso) !== "upcoming");
  return (owed ?? open[0] ?? followUps[0])?.checkpoint ?? "MONTH_3";
}

const CHECKPOINT_ADJECTIVES: Record<OutcomeCheckpoint, string> = {
  MONTH_3: "3-month",
  MONTH_6: "6-month",
  MONTH_12: "12-month"
};

export function seedHint(source: OutcomeFollowUp): string {
  return `Filled from the ${CHECKPOINT_ADJECTIVES[source.checkpoint]} record.`;
}

export function seedSource(followUps: OutcomeFollowUp[], selected: OutcomeFollowUp): OutcomeFollowUp | null {
  if (selected.recordedAt) return null;
  const earlier = followUps.slice(0, followUps.indexOf(selected)).filter((f) => f.status === "RECORDED");
  return earlier.at(-1) ?? null;
}

function text(value: Money | number | null | undefined): string {
  return value === null || value === undefined ? "" : String(value);
}

export function formFrom(followUp: OutcomeFollowUp, seed: OutcomeFollowUp | null, options: WorkshopOutcomes["prototypeOptions"]): OutcomeForm {
  const source = seed ?? followUp;
  const saved = new Map(source.prototypes.filter((p) => p.stageEntryId).map((p) => [p.stageEntryId, p]));
  const listed = options.map((o) => saved.get(o.stageEntryId) ?? { stageEntryId: o.stageEntryId, name: o.name, adopted: false, unitsMade: null });
  const known = new Set(options.map((o) => o.stageEntryId));
  return {
    prototypeAdopted: Boolean(source.prototypeAdopted),
    prototypes: [...listed, ...source.prototypes.filter((p) => !p.stageEntryId || !known.has(p.stageEntryId))],
    unitsMade: text(source.unitsMade),
    ordersCount: text(source.ordersCount),
    ordersValue: text(source.ordersValue),
    events: followUp.events.map((e) => ({ ...e, salesValue: text(e.salesValue) })),
    incomes: source.incomes.map((i) => ({ ...i, monthlyIncomeBefore: text(i.monthlyIncomeBefore), monthlyIncomeNow: text(i.monthlyIncomeNow) })),
    notes: followUp.notes ?? ""
  };
}

export function earlierEvents(followUps: OutcomeFollowUp[], selected: OutcomeFollowUp): OutcomeFollowUp[] {
  return followUps.slice(0, followUps.indexOf(selected)).filter((f) => f.status === "RECORDED" && f.events.length > 0);
}

const EVENT_KIND_LABELS: Record<OutcomeEventKind, string> = { EXHIBITION: "Exhibition", FAIR: "Fair" };

export function eventLine(event: OutcomeEvent): string {
  return [EVENT_KIND_LABELS[event.kind], [event.name, event.place].filter(Boolean).join(", "), event.startsOn ? formatDate(event.startsOn) : ""]
    .filter(Boolean)
    .join(" · ");
}

function count(value: string): number | null {
  const trimmed = value.trim();
  return trimmed ? Number.parseInt(trimmed, 10) : null;
}

function money(value: Money): string | null {
  const trimmed = text(value).trim();
  return trimmed ? trimmed : null;
}

function blankToNull(value: string | null): string | null {
  const trimmed = (value ?? "").trim();
  return trimmed ? trimmed : null;
}

export function bodyFrom(form: OutcomeForm, version: number, status: "RECORDED" | "UNREACHABLE") {
  const recorded = form.prototypes.filter((p) => p.adopted || p.unitsMade !== null || !p.stageEntryId);
  return {
    version,
    status,
    prototypeAdopted: form.prototypeAdopted || recorded.some((p) => p.adopted),
    prototypes: recorded.map((p) => ({ stageEntryId: p.stageEntryId, name: p.name.trim(), adopted: p.adopted, unitsMade: p.unitsMade })),
    unitsMade: count(form.unitsMade),
    ordersCount: count(form.ordersCount),
    ordersValue: money(form.ordersValue),
    events: form.events.map((e) => ({
      kind: e.kind,
      name: e.name.trim(),
      place: blankToNull(e.place),
      startsOn: e.startsOn || null,
      endsOn: e.endsOn || null,
      ordersCount: e.ordersCount,
      salesValue: money(e.salesValue)
    })),
    incomes: form.incomes.map((i) => ({
      artisanId: i.artisanId,
      artisanName: i.artisanName.trim(),
      monthlyIncomeBefore: money(i.monthlyIncomeBefore),
      monthlyIncomeNow: money(i.monthlyIncomeNow),
      note: blankToNull(i.note)
    })),
    notes: blankToNull(form.notes)
  };
}

export type OutcomeAttention = "outcomesAdopted" | "outcomesUnits" | "outcomesOrders" | "outcomesEvents" | "outcomesIncome" | "outcomesOverdue";

export type OutcomeTilesSummary = {
  scope: "estate" | "posted";
  scopeLabel: string;
  followUps: { due: number; recorded: number; overdue: number };
  adoption: { workshops: number; adopted: number; rate: number | null };
  unitsMade: number;
  orders: { count: number; value: Money };
  events: { exhibitions: number; fairs: number };
  income: { artisans: number; medianChangePercent: number | null };
};

export function fetchOutcomeTiles() {
  return apiFetch<OutcomeTilesSummary>("/ministry-dashboard/outcomes");
}

export function formProblem(form: OutcomeForm): string | null {
  if (form.events.some((e) => !e.name.trim())) return "Name every exhibition and fair.";
  if (form.events.some((e) => e.startsOn && e.endsOn && e.endsOn < e.startsOn)) return "An event cannot end before it starts.";
  if (form.incomes.some((i) => !i.artisanName.trim())) return "Choose an artisan on every income row.";
  return null;
}
