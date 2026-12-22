"use client";

import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";

import { useUnloadWarning } from "@/components/hooks/useUnloadWarning";
import { FollowUpFields, OutcomeSection, useOutcomeForm } from "@/components/outcomes/FollowUpForm";
import { OutcomePhotos } from "@/components/outcomes/OutcomePhotos";
import { ActionGroup } from "@/components/ui/ActionGroup";
import { useToast } from "@/components/ui/Toast";
import { UnsavedChangesDialog } from "@/components/UnsavedChangesDialog";
import { useLeaveGuard } from "@/components/UnsavedChangesGuard";
import { ApiError } from "@/lib/api";
import {
  bodyFrom,
  earlierEvents,
  fetchOutcomes,
  formFrom,
  formProblem,
  saveOutcome,
  seedHint,
  seedSource,
  type OutcomeCheckpoint,
  type OutcomeFollowUp,
  type WorkshopOutcomes
} from "@/lib/outcomes";
import { trackAction } from "@/lib/screens/tracker";

type SaveStatus = "RECORDED" | "UNREACHABLE";

export function FollowUpEditor({
  data,
  followUp,
  onSaved,
  onDirtyChange,
  onOpenCheckpoint
}: {
  data: WorkshopOutcomes;
  followUp: OutcomeFollowUp;
  onSaved: (saved: OutcomeFollowUp | null) => void;
  onDirtyChange: (dirty: boolean) => void;
  onOpenCheckpoint: (checkpoint: OutcomeCheckpoint) => void;
}) {
  const seed = seedSource(data.followUps, followUp);
  const { form, dirty, change, markSaved, reset, replace } = useOutcomeForm(formFrom(followUp, seed, data.prototypeOptions));
  const [saving, setSaving] = useState<SaveStatus | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [conflict, setConflict] = useState<{ status: SaveStatus; message: string } | null>(null);
  const [resolving, setResolving] = useState<"load" | "mine" | null>(null);
  const [leaveOpen, setLeaveOpen] = useState(false);
  const { completeLeave, abandonLeave } = useLeaveGuard(dirty, () => setLeaveOpen(true));
  useUnloadWarning(dirty && data.canRecord);
  const { toast } = useToast();
  const disabled = !data.canRecord || saving !== null || resolving !== null;

  useEffect(() => {
    onDirtyChange(dirty);
  }, [dirty, onDirtyChange]);

  async function save(status: SaveStatus): Promise<boolean> {
    const invalid = formProblem(form);
    if (invalid) {
      setProblem(invalid);
      return false;
    }
    return send(status, followUp.version);
  }

  async function send(status: SaveStatus, version: number): Promise<boolean> {
    setSaving(status);
    setProblem(null);
    try {
      const saved = await saveOutcome(data.workshopId, followUp.checkpoint, bodyFrom(form, version, status));
      markSaved();
      trackAction("save");
      toast({ title: "Outcomes saved.", tone: "success" });
      onSaved(saved);
      return true;
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setConflict({ status, message: error.message });
      } else {
        setProblem(error instanceof ApiError ? error.message : "The outcomes weren't saved. Try again.");
      }
      return false;
    } finally {
      setSaving(null);
    }
  }

  async function latest() {
    try {
      const fresh = await fetchOutcomes(data.workshopId);
      const current = fresh.followUps.find((f) => f.checkpoint === followUp.checkpoint);
      return current ? { fresh, current } : null;
    } catch (error) {
      toast({ title: error instanceof ApiError ? error.message : "The saved version didn't load. Try again.", tone: "error" });
      return null;
    }
  }

  async function loadSaved() {
    setResolving("load");
    const found = await latest();
    setResolving(null);
    if (!found) return;
    setConflict(null);
    replace(formFrom(found.current, seedSource(found.fresh.followUps, found.current), found.fresh.prototypeOptions));
    onSaved(null);
  }

  async function saveMine() {
    if (!conflict) return;
    const invalid = formProblem(form);
    if (invalid) {
      setProblem(invalid);
      return;
    }
    setResolving("mine");
    const found = await latest();
    setResolving(null);
    if (!found) return;
    setConflict(null);
    await send(conflict.status, found.current.version);
  }

  return (
    <div className="grid gap-4">
      {seed && data.canRecord ? <p className="text-sm text-ink-500">{seedHint(seed)}</p> : null}
      <FollowUpFields
        form={form}
        change={change}
        data={data}
        disabled={disabled}
        earlier={earlierEvents(data.followUps, followUp)}
        onOpenCheckpoint={data.canRecord ? onOpenCheckpoint : undefined}
      />
      <OutcomeSection title="Photos">
        <OutcomePhotos workshopId={data.workshopId} checkpoint={followUp.checkpoint} followUpId={followUp.id} canRecord={data.canRecord} />
      </OutcomeSection>
      {problem ? (
        <p role="alert" className="rounded-md border border-error-600/30 bg-error-100 px-3 py-2 text-sm text-error-600">
          {problem}
        </p>
      ) : null}
      {conflict ? (
        <div role="alert" className="grid gap-3 rounded-md border border-amber-500 bg-amber-100 px-4 py-3 text-sm text-amber-800">
          <p>{conflict.message}</p>
          <ActionGroup>
            <button type="button" className="field-button-secondary" disabled={disabled} onClick={() => void loadSaved()}>
              {resolving === "load" ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
              Load the saved version
            </button>
            <button type="button" className="field-button" disabled={disabled} onClick={() => void saveMine()}>
              {resolving === "mine" || saving !== null ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
              Save mine over it
            </button>
          </ActionGroup>
        </div>
      ) : data.canRecord ? (
        <ActionGroup>
          <button type="button" className="field-button-secondary" disabled={disabled} onClick={() => void save("UNREACHABLE")}>
            {saving === "UNREACHABLE" ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
            Couldn&apos;t reach them
          </button>
          <button type="button" className="field-button" disabled={disabled} onClick={() => void save("RECORDED")}>
            {saving === "RECORDED" ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
            Save outcomes
          </button>
        </ActionGroup>
      ) : null}
      <UnsavedChangesDialog
        open={leaveOpen}
        saving={saving !== null}
        onKeepEditing={() => {
          setLeaveOpen(false);
          abandonLeave();
        }}
        onDiscard={() => {
          setLeaveOpen(false);
          reset();
          completeLeave();
        }}
        onSave={() => {
          void save("RECORDED").then((ok) => {
            setLeaveOpen(false);
            if (ok) completeLeave();
            else abandonLeave();
          });
        }}
      />
    </div>
  );
}
