"use client";

import { Plus, Trash2 } from "lucide-react";

import { CountField, RupeeField, TextField } from "@/components/outcomes/OutcomeInputs";
import { ActionGroup } from "@/components/ui/ActionGroup";
import { CalendarField } from "@/components/ui/CalendarField";
import { SegmentedChoice } from "@/components/ui/SegmentedChoice";
import type { OutcomeEvent } from "@/lib/outcomes";

const KINDS = [
  { value: "EXHIBITION", label: "Exhibition" },
  { value: "FAIR", label: "Fair" }
];

const BLANK: OutcomeEvent = {
  kind: "EXHIBITION",
  name: "",
  place: null,
  startsOn: null,
  endsOn: null,
  ordersCount: null,
  salesValue: ""
};

export function EventRows({
  rows,
  disabled,
  emptyText,
  onChange
}: {
  rows: OutcomeEvent[];
  emptyText: string;
  disabled: boolean;
  onChange: (rows: OutcomeEvent[]) => void;
}) {
  const update = (index: number, patch: Partial<OutcomeEvent>) =>
    onChange(rows.map((row, at) => (at === index ? { ...row, ...patch } : row)));
  return (
    <div className="grid gap-3">
      {rows.length ? (
        <ul className="grid gap-3">
          {rows.map((row, index) => (
            <li key={row.id ?? index} className="grid gap-3 rounded-md border border-line-200 bg-surface-50 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <SegmentedChoice
                  label="Kind"
                  value={row.kind}
                  options={KINDS}
                  disabled={disabled}
                  onChange={(kind) => update(index, { kind: kind as OutcomeEvent["kind"] })}
                />
                {disabled ? null : (
                  <button
                    type="button"
                    className="field-button-secondary"
                    onClick={() => onChange(rows.filter((_, at) => at !== index))}
                  >
                    <Trash2 className="h-4 w-4" aria-hidden />
                    Remove
                  </button>
                )}
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <TextField label="Name" value={row.name} disabled={disabled} onChange={(name) => update(index, { name })} />
                <TextField label="Place" value={row.place ?? ""} disabled={disabled} onChange={(place) => update(index, { place })} />
                <CalendarField label="Starts" value={row.startsOn ?? ""} disabled={disabled} onChange={(startsOn) => update(index, { startsOn })} />
                <CalendarField
                  label="Ends"
                  value={row.endsOn ?? ""}
                  min={row.startsOn ?? undefined}
                  disabled={disabled}
                  onChange={(endsOn) => update(index, { endsOn })}
                />
                <CountField
                  label="Orders"
                  value={row.ordersCount === null ? "" : String(row.ordersCount)}
                  disabled={disabled}
                  onChange={(value) => update(index, { ordersCount: value === "" ? null : Number.parseInt(value, 10) })}
                />
                <RupeeField
                  label="Sales"
                  value={String(row.salesValue ?? "")}
                  disabled={disabled}
                  onChange={(salesValue) => update(index, { salesValue })}
                />
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-ink-500">{emptyText}</p>
      )}
      {disabled ? null : (
        <ActionGroup align="start">
          <button type="button" className="field-button-secondary" onClick={() => onChange([...rows, { ...BLANK }])}>
            <Plus className="h-4 w-4" aria-hidden />
            Add an exhibition or fair
          </button>
        </ActionGroup>
      )}
    </div>
  );
}
