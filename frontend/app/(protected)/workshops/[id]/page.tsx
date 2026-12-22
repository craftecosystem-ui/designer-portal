"use client";

import { useParams } from "next/navigation";
import { MapPinned } from "lucide-react";

import { FieldVisitReportLink } from "@/components/fieldVisitReport/FieldVisitReportLink";
import { ExistingMedia } from "@/components/media/ExistingMedia";
import { RecordFieldList, RecordViewPage } from "@/components/records/RecordView";
import { workshopFields } from "@/components/records/recordFields";
import { ScopeThemesLink } from "@/components/themes/ScopeThemesLink";
import type { Workshop } from "@/lib/types";
import { workshopDisplayTitle } from "@/lib/workshopTitle";

export default function WorkshopViewPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <RecordViewPage<Workshop>
      kind="workshop"
      id={id}
      endpoint={`/workshops/${encodeURIComponent(id)}`}
      noun="workshop"
      icon={<MapPinned className="h-5 w-5" aria-hidden />}
      titleOf={(workshop) => workshopDisplayTitle(workshop)}
      collabType="workshop"
    >
      {(workshop) => (
        <>
          <RecordFieldList rows={workshopFields(workshop)} />
          <ExistingMedia linkedRecordType="workshop" linkedRecordId={workshop.id} recordHold={null} title="Media" readOnly />
          <ScopeThemesLink scope="WORKSHOP" scopeId={workshop.id} label={workshopDisplayTitle(workshop)} />
          <FieldVisitReportLink workshopId={workshop.id} />
        </>
      )}
    </RecordViewPage>
  );
}
