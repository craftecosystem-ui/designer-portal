"use client";

import { useState } from "react";
import { ImagePlus, Loader2 } from "lucide-react";

import { ExistingMedia } from "@/components/media/ExistingMedia";
import { ActionGroup } from "@/components/ui/ActionGroup";
import { ApiError } from "@/lib/api";
import { uploadMediaBatch } from "@/lib/media";
import { OUTCOME_MEDIA_LINK, fileOutcomePhotos, type OutcomeCheckpoint } from "@/lib/outcomes";

export function OutcomePhotos({
  workshopId,
  checkpoint,
  followUpId,
  canRecord,
  onUploaded
}: {
  workshopId: string;
  checkpoint: OutcomeCheckpoint;
  followUpId: string;
  canRecord: boolean;
  onUploaded?: (count: number) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [generation, setGeneration] = useState(0);

  async function upload(files: File[]) {
    if (!files.length) return;
    setBusy(true);
    setProblem(null);
    try {
      const batch = await uploadMediaBatch({ files, linkedRecordType: OUTCOME_MEDIA_LINK, linkedRecordId: followUpId });
      if (batch.uploaded.length) await fileOutcomePhotos(workshopId, checkpoint, batch.uploaded.map((media) => media.id));
      if (batch.failed.length) setProblem(`${batch.failed.length} of ${files.length} photos didn't upload. Try them again.`);
      onUploaded?.(batch.uploaded.length);
    } catch (error) {
      setProblem(error instanceof ApiError || error instanceof Error ? error.message : "The photos didn't upload.");
    } finally {
      setBusy(false);
      setGeneration((value) => value + 1);
    }
  }

  return (
    <div className="grid gap-3">
      <ExistingMedia
        key={`${followUpId}-${generation}`}
        linkedRecordType={OUTCOME_MEDIA_LINK}
        linkedRecordId={followUpId}
        recordHold={null}
        title="Photos"
        readOnly={!canRecord}
      />
      {problem ? (
        <p role="alert" className="text-sm text-error-600">
          {problem}
        </p>
      ) : null}
      {canRecord ? (
        <ActionGroup align="start">
          <label className={`file-trigger ${busy ? "pointer-events-none opacity-60" : ""}`}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <ImagePlus className="h-4 w-4" aria-hidden />}
            {busy ? "Uploading…" : "Add photos"}
            <input
              className="hidden"
              type="file"
              accept="image/*"
              multiple
              disabled={busy}
              onChange={(event) => {
                const files = Array.from(event.target.files ?? []);
                event.target.value = "";
                void upload(files);
              }}
            />
          </label>
        </ActionGroup>
      ) : null}
    </div>
  );
}
