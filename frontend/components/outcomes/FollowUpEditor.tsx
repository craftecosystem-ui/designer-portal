"use client";

import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";

import { FollowUpFields, OutcomeSection, useOutcomeForm } from "@/components/outcomes/FollowUpForm";
import { OutcomePhotos } from "@/components/outcomes/OutcomePhotos";
import { ActionGroup } from "@/components/ui/ActionGroup";
import { useToast } from "@/components/ui/Toast";
import { UnsavedChangesDialog } from "@/components/UnsavedChangesDialog";
import { useLeaveGuard } from "@/components/UnsavedChangesGuard";
import { ApiError } from "@/lib/api";
import {
  bodyFrom,
  formFrom,
  formProblem,
  saveOutcome,
  seedHint,
  seedSource,
  type OutcomeFollowUp,
  type WorkshopOutcomes
} from "@/lib/outcomes";
import { trackAction } from "@/lib/screens/tracker";

export function FollowUpEditor({
  data,
  followUp,
  onSaved,
  onDirtyChange
}: {
  data: WorkshopOutcomes;
  followUp: OutcomeFollowUp;
  onSaved: (saved: OutcomeFollowUp | null) => void;
  onDirtyChange: (dirty: boolean) => void;
}) {
  const seed = seedSource(data.followUps, followUp);
  const { form, dirty, change, markSaved, reset } = useOutcomeForm(formFrom(seed ?? followUp, data.prototypeOptions, followUp.notes));
  const [saving, setSaving] = useState<"RECORDED" | "UNREACHABLE" | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [leaveOpen, setLeaveOpen] = useState(false);
  const { completeLeave, abandonLeave } = useLeaveGuard(dirty, () => setLeaveOpen(true));
  const { toast } = useToast();
  const disabled = !data.canRecord || saving !== null;

  useEffect(() => {
    onDirtyChange(dirty);
  }, [dirty, onDirtyChange]);

  async function save(status: "RECORDED" | "UNREACHABLE"): Promise<boolean> {
    const invalid = formProblem(form);
    if (invalid) {
      setProblem(invalid);
      return false;
    }
    setSaving(status);
    setProblem(null);
    try {
      const saved = await saveOutcome(data.workshopId, followUp.checkpoint, bodyFrom(form, followUp.version, status));
      markSaved();
      trackAction("save");
      toast({ title: "Outcomes saved.", tone: "success" });
      onSaved(saved);
      return true;
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        toast({ title: error.message, tone: "error" });
        onSaved(null);
      } else {
        setProblem(error instanceof ApiError ? error.message : "The outcomes weren't saved. Try again.");
      }
      return false;
    } finally {
      setSaving(null);
    }
  }

  return (
    <div className="grid gap-4">
      {seed && data.canRecord ? <p className="text-sm text-ink-500">{seedHint(seed)}</p> : null}
      <FollowUpFields form={form} change={change} data={data} disabled={disabled} />
      <OutcomeSection title="Photos">
        <OutcomePhotos workshopId={data.workshopId} checkpoint={followUp.checkpoint} followUpId={followUp.id} canRecord={data.canRecord} />
      </OutcomeSection>
      {problem ? (
        <p role="alert" className="rounded-md border border-error-600/30 bg-error-100 px-3 py-2 text-sm text-error-600">
          {problem}
        </p>
      ) : null}
      {data.canRecord ? (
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
