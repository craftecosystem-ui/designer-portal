"use client";

import { Activity } from "lucide-react";

import { PageHeader } from "@/components/PageHeader";
import { RestrictedPanel } from "@/components/settings/RestrictedPanel";
import { useAuth } from "@/components/AuthProvider";
import { UsageDashboard } from "@/components/usage/UsageDashboard";
import { isAdmin, isMasterAdmin } from "@/lib/permissions";

export default function UsagePage() {
  const { user, loading: authLoading } = useAuth();

  const header = (
    <PageHeader
      title="Usage"
      description="Screen usage, speed and errors. Anonymous totals."
      icon={<Activity className="h-5 w-5" aria-hidden />}
    />
  );

  if (authLoading) {
    return (
      <>
        {header}
        <section className="panel p-6 text-sm text-ink-500">Checking access…</section>
      </>
    );
  }

  if (!isAdmin(user)) {
    return (
      <>
        {header}
        <RestrictedPanel title="Admin access required" body="Admins only." />
      </>
    );
  }

  return (
    <>
      {header}
      <UsageDashboard canReadOneAccount={isMasterAdmin(user)} />
    </>
  );
}
