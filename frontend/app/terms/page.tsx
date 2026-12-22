"use client";

import { WorkshopLogo } from "@/components/WorkshopLogo";
import { TermsView } from "@/components/usage/TermsView";

export default function TermsPage() {
  return (
    <TermsView
      portalName="Design Prototype Workshop"
      commissionedFor="workshop"
      logo={<WorkshopLogo className="h-9 w-9 shrink-0 rounded-lg" />}
    />
  );
}
