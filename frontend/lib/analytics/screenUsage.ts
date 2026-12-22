import { apiFetch } from "@/lib/api";
import type { UsageWindow } from "@/lib/usage";

export type ScreenClientFilter = "all" | "web" | "android";

type Withholding = { withheld: boolean; withheldBecause: string | null };

export type ScreenClientFigures = Withholding & {
  views: number | null;
  identifiedUsers: number | null;
  avgDurationMs: number | null;
  timeMs: number | null;
};

export type ScreenFigures = Withholding & {
  screen: string;
  views: number | null;
  identifiedUsers: number | null;
  avgDurationMs: number | null;
  p50DurationMs: number | null;
  timeMs: number | null;
  actions: Record<string, number> | null;
  byClient: { web: ScreenClientFigures; android: ScreenClientFigures };
};

export type ScreenUsagePage = {
  window: UsageWindow;
  clientApp: ScreenClientFilter;
  total: number;
  screens: ScreenFigures[];
  nextCursor: string | null;
  minimumIdentifiedUsers: number;
  notes: string[];
};

export type ActionFigures = Withholding & {
  action: string;
  count: number | null;
  identifiedUsers: number | null;
  byClient: { web: number; android: number } | null;
  topScreens: Array<{ screen: string; count: number }> | null;
};

export type ActionUsage = {
  window: UsageWindow;
  clientApp: ScreenClientFilter;
  actions: ActionFigures[];
  minimumIdentifiedUsers: number;
  notes: string[];
};

export type ScreenTimelinePoint = Withholding & {
  bucket: string;
  views: number | null;
  timeMs: number | null;
  actions: number | null;
  identifiedUsers: number | null;
};

export type ScreenTimeline = {
  window: UsageWindow;
  bucket: "day" | "hour";
  clientApp: ScreenClientFilter;
  screen: string | null;
  series: ScreenTimelinePoint[];
  minimumIdentifiedUsers: number;
  notes: string[];
};

type Range = { from: string; to: string; clientApp: ScreenClientFilter };

function rangeQuery({ from, to, clientApp }: Range): URLSearchParams {
  return new URLSearchParams({ from, to, clientApp });
}

export function loadScreenUsage(params: Range & { cursor?: string | null }): Promise<ScreenUsagePage> {
  const search = rangeQuery(params);
  if (params.cursor) search.set("cursor", params.cursor);
  return apiFetch<ScreenUsagePage>(`/usage/app-screens?${search.toString()}`);
}

export function loadActionUsage(params: Range): Promise<ActionUsage> {
  return apiFetch<ActionUsage>(`/usage/app-actions?${rangeQuery(params).toString()}`);
}

export function loadScreenTimeline(params: Range & { bucket: "day" | "hour" }): Promise<ScreenTimeline> {
  const search = rangeQuery(params);
  search.set("bucket", params.bucket);
  return apiFetch<ScreenTimeline>(`/usage/app-screens/timeline?${search.toString()}`);
}

const ACTION_LABELS: Record<string, string> = {
  save: "Save",
  submit: "Submit",
  upload: "Upload",
  approve: "Approve",
  reject: "Reject",
  "send-back": "Send back",
  record: "Record",
  export: "Export",
  download: "Download",
  share: "Share",
  delete: "Delete"
};

export function actionLabel(action: string): string {
  return ACTION_LABELS[action] ?? action;
}

export function screenLabel(name: string): string {
  return name
    .split(".")
    .map((part) => part.replace(/-/g, " "))
    .map((part, index) => (index === 0 ? part.charAt(0).toUpperCase() + part.slice(1) : part))
    .join(" · ");
}

export function timeOnScreenText(ms: number | null): string {
  if (ms === null) return "—";
  if (ms < 1000) return "under 1 s";
  const seconds = Math.round(ms / 1000);
  if (seconds < 60) return `${seconds} s`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} min ${seconds % 60} s`;
  const hours = Math.floor(minutes / 60);
  return `${hours} h ${minutes % 60} min`;
}
