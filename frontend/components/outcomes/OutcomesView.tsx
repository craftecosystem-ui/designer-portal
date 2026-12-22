"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Loader2 } from "lucide-react";

import { useConfirm } from "@/components/dialogs";
import { EmptyState } from "@/components/EmptyState";
import { FollowUpEditor } from "@/components/outcomes/FollowUpEditor";
import { ReportFollowUps } from "@/components/outcomes/ReportFollowUps";
import { Badge } from "@/components/ui/Badge";
import { SegmentedChoice } from "@/components/ui/SegmentedChoice";
import { ApiError } from "@/lib/api";
import { formatDate } from "@/lib/format";
import {
  STANDING_LABELS,
  defaultCheckpoint,
  fetchOutcomes,
  standingOf,
  type OutcomeCheckpoint,
  type OutcomeFollowUp,
  type WorkshopOutcomes
} from "@/lib/outcomes";

function todayIso(): string {
  return new Date().toLocaleDateString("en-CA");
}

function FollowUpHeading({ followUp, today }: { followUp: OutcomeFollowUp; today: string }) {
  const standing = standingOf(followUp, today);
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ink-700">
      <span>Due {formatDate(followUp.dueOn)}</span>
      <Badge tone={standing === "overdue" ? "attention" : "note"}>{STANDING_LABELS[standing]}</Badge>
      {followUp.recordedAt ? (
        <span className="text-ink-500">
          Recorded{followUp.recordedByName ? ` by ${followUp.recordedByName}` : ""} on {formatDate(followUp.recordedAt)}
        </span>
      ) : null}
    </div>
  );
}

export function OutcomesView({ workshopId }: { workshopId: string }) {
  const [data, setData] = useState<WorkshopOutcomes | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checkpoint, setCheckpoint] = useState<OutcomeCheckpoint | null>(null);
  const generation = useRef(0);
  const dirty = useRef(false);
  const today = useMemo(() => todayIso(), []);
  const confirm = useConfirm();
  const trackDirty = useCallback((value: boolean) => {
    dirty.current = value;
  }, []);

  async function choose(next: OutcomeCheckpoint) {
    if (dirty.current) {
      const discard = await confirm({
        title: "Discard your changes?",
        body: "This follow-up has changes that aren't saved.",
        confirmLabel: "Discard",
        tone: "danger"
      });
      if (!discard) return;
    }
    dirty.current = false;
    setCheckpoint(next);
  }

  const load = useCallback(async () => {
    const mine = (generation.current += 1);
    try {
      const fetched = await fetchOutcomes(workshopId);
      if (mine !== generation.current) return;
      setData(fetched);
      setError(null);
      setCheckpoint((current) => current ?? defaultCheckpoint(fetched.followUps, today));
    } catch (err) {
      if (mine === generation.current) setError(err instanceof ApiError ? err.message : "The outcomes didn't load.");
    }
  }, [workshopId, today]);

  useEffect(() => {
    void load();
  }, [load]);

  if (error && !data) return <p role="alert" className="panel p-5 text-sm text-error-600">{error}</p>;
  if (!data) {
    return (
      <p className="panel flex items-center gap-2 p-5 text-sm text-ink-500">
        <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Loading outcomes…
      </p>
    );
  }
  if (!data.followUps.length) return <EmptyState title="No follow-ups yet" body="Add the workshop's end date to plan its follow-ups." />;

  const selected = data.followUps.find((f) => f.checkpoint === checkpoint) ?? data.followUps[0];
  return (
    <div className="grid gap-4">
      {data.readOnlyReason ? <p className="section-band border border-line-200 px-4 py-3 text-sm text-ink-700">{data.readOnlyReason}</p> : null}
      <div className="grid gap-3">
        <SegmentedChoice
          label="Follow-up"
          value={selected.checkpoint}
          options={data.followUps.map((f) => ({ value: f.checkpoint, label: f.label }))}
          onChange={(value) => void choose(value as OutcomeCheckpoint)}
        />
        <FollowUpHeading followUp={selected} today={today} />
      </div>
      <FollowUpEditor
        key={`${selected.id}-${selected.version}`}
        data={data}
        followUp={selected}
        onSaved={() => void load()}
        onDirtyChange={trackDirty}
      />
      <ReportFollowUps rows={data.fromReport} checkpoint={selected.checkpoint} />
    </div>
  );
}
