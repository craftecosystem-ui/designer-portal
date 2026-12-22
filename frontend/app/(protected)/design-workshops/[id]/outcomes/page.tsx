"use client";

import { use } from "react";
import Link from "next/link";
import { TrendingUp } from "lucide-react";

import { OutcomesView } from "@/components/outcomes/OutcomesView";
import { PageHeader } from "@/components/PageHeader";

export default function DesignWorkshopOutcomesPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);

  return (
    <>
      <PageHeader
        title="Outcomes"
        description="What came of the workshop at 3, 6 and 12 months."
        icon={<TrendingUp className="h-5 w-5" aria-hidden />}
        actions={
          <Link href={`/design-workshops/${id}`} className="field-button-secondary">
            All 22 stages
          </Link>
        }
      />
      <OutcomesView workshopId={id} />
    </>
  );
}
