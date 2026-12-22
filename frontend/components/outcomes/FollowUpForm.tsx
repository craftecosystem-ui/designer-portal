"use client";

import { useState, type ReactNode } from "react";

import { EventRows } from "@/components/outcomes/EventRows";
import { IncomeRows } from "@/components/outcomes/IncomeRows";
import { CountField, RupeeField } from "@/components/outcomes/OutcomeInputs";
import { PrototypeRows } from "@/components/outcomes/PrototypeRows";
import { Toggle } from "@/components/ui/Toggle";
import { eventLine, type OutcomeCheckpoint, type OutcomeFollowUp, type OutcomeForm, type WorkshopOutcomes } from "@/lib/outcomes";

export function OutcomeSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="panel grid gap-4 p-5">
      <h3 className="font-display text-base font-bold text-ink-900">{title}</h3>
      {children}
    </section>
  );
}

export function useOutcomeForm(initial: OutcomeForm) {
  const [form, setForm] = useState(initial);
  const [dirty, setDirty] = useState(false);
  const change = <K extends keyof OutcomeForm>(key: K, value: OutcomeForm[K]) => {
    setForm((current) => ({ ...current, [key]: value }));
    setDirty(true);
  };
  const replace = (next: OutcomeForm) => {
    setForm(next);
    setDirty(false);
  };
  return { form, dirty, change, markSaved: () => setDirty(false), reset: () => replace(initial), replace };
}

function EarlierEvents({
  earlier,
  onOpenCheckpoint
}: {
  earlier: OutcomeFollowUp[];
  onOpenCheckpoint?: (checkpoint: OutcomeCheckpoint) => void;
}) {
  return (
    <div className="grid gap-3">
      {earlier.map((followUp) => (
        <div key={followUp.id} className="grid gap-1.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs font-medium text-ink-500">Recorded at {followUp.label}</p>
            {onOpenCheckpoint ? (
              <button
                type="button"
                className="text-sm font-medium text-purple-700 hover:underline dark:text-purple-300"
                aria-label={`Edit the ${followUp.label} follow-up`}
                onClick={() => onOpenCheckpoint(followUp.checkpoint)}
              >
                Edit
              </button>
            ) : null}
          </div>
          <ul className="grid gap-1 text-sm text-ink-700">
            {followUp.events.map((event, index) => (
              <li key={event.id ?? index}>{eventLine(event)}</li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

export function FollowUpFields({
  form,
  change,
  data,
  disabled,
  earlier,
  onOpenCheckpoint
}: {
  form: OutcomeForm;
  change: ReturnType<typeof useOutcomeForm>["change"];
  data: WorkshopOutcomes;
  disabled: boolean;
  earlier: OutcomeFollowUp[];
  onOpenCheckpoint?: (checkpoint: OutcomeCheckpoint) => void;
}) {
  return (
    <>
      <OutcomeSection title="Adoption">
        <Toggle
          label="A prototype was adopted"
          checked={form.prototypeAdopted}
          disabled={disabled}
          onChange={(value) => change("prototypeAdopted", value)}
        />
        <PrototypeRows rows={form.prototypes} options={data.prototypeOptions} disabled={disabled} onChange={(rows) => change("prototypes", rows)} />
      </OutcomeSection>
      <OutcomeSection title="Production and orders">
        <div className="grid gap-3 sm:grid-cols-3">
          <CountField label="Units made since the workshop" value={form.unitsMade} disabled={disabled} onChange={(v) => change("unitsMade", v)} />
          <CountField label="Orders since the workshop" value={form.ordersCount} disabled={disabled} onChange={(v) => change("ordersCount", v)} />
          <RupeeField label="Order value since the workshop" value={form.ordersValue} disabled={disabled} onChange={(v) => change("ordersValue", v)} />
        </div>
      </OutcomeSection>
      <OutcomeSection title="Exhibitions and fairs">
        {earlier.length ? <EarlierEvents earlier={earlier} onOpenCheckpoint={onOpenCheckpoint} /> : null}
        <EventRows emptyText={earlier.length ? "None since then." : "None recorded."} rows={form.events} disabled={disabled} onChange={(rows) => change("events", rows)} />
      </OutcomeSection>
      <OutcomeSection title="Artisan income">
        <IncomeRows rows={form.incomes} options={data.artisanOptions} disabled={disabled} onChange={(rows) => change("incomes", rows)} />
      </OutcomeSection>
      <OutcomeSection title="Notes">
        <label className="sr-only" htmlFor="outcome-notes">
          Notes
        </label>
        <textarea
          id="outcome-notes"
          className="field-input min-h-28"
          value={form.notes}
          maxLength={4000}
          disabled={disabled}
          onChange={(event) => change("notes", event.target.value)}
        />
      </OutcomeSection>
    </>
  );
}
