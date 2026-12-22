"use client";

import { useId } from "react";
import { Plus, Trash2 } from "lucide-react";

import { RupeeField, TextField } from "@/components/outcomes/OutcomeInputs";
import { ActionGroup } from "@/components/ui/ActionGroup";
import { SearchableSelect } from "@/components/ui/SearchableSelect";
import type { OutcomeIncome, WorkshopOutcomes } from "@/lib/outcomes";

const TYPED = "typed:";

function ArtisanPick({
  row,
  options,
  disabled,
  onPick
}: {
  row: OutcomeIncome;
  options: WorkshopOutcomes["artisanOptions"];
  disabled: boolean;
  onPick: (patch: Pick<OutcomeIncome, "artisanId" | "artisanName">) => void;
}) {
  const id = useId();
  const choices = options.map((o) => ({ value: o.artisanId ?? `${TYPED}${o.artisanName}`, label: o.artisanName }));
  const value = row.artisanId ?? (row.artisanName ? `${TYPED}${row.artisanName}` : "");
  if (value && !choices.some((c) => c.value === value)) choices.push({ value, label: row.artisanName });
  return (
    <div className="grid min-w-0 gap-1.5">
      <label htmlFor={id} className="field-label">
        Artisan
      </label>
      <SearchableSelect
        id={id}
        value={value}
        options={choices}
        disabled={disabled}
        placeholder="Choose an artisan"
        createAction={{ label: (term) => `Use “${term}”`, onCreate: (term) => onPick({ artisanId: null, artisanName: term.trim() }) }}
        onChange={(next) => {
          const label = choices.find((c) => c.value === next)?.label ?? "";
          onPick(next.startsWith(TYPED) ? { artisanId: null, artisanName: label } : { artisanId: next || null, artisanName: label });
        }}
      />
    </div>
  );
}

export function IncomeRows({
  rows,
  options,
  disabled,
  onChange
}: {
  rows: OutcomeIncome[];
  options: WorkshopOutcomes["artisanOptions"];
  disabled: boolean;
  onChange: (rows: OutcomeIncome[]) => void;
}) {
  const update = (index: number, patch: Partial<OutcomeIncome>) =>
    onChange(rows.map((row, at) => (at === index ? { ...row, ...patch } : row)));
  const blank: OutcomeIncome = { artisanId: null, artisanName: "", monthlyIncomeBefore: "", monthlyIncomeNow: "", note: null };
  return (
    <div className="grid gap-3">
      {rows.length ? (
        <ul className="grid gap-3">
          {rows.map((row, index) => (
            <li key={row.id ?? index} className="grid gap-3 rounded-md border border-line-200 bg-surface-50 p-3 sm:grid-cols-2">
              <ArtisanPick row={row} options={options} disabled={disabled} onPick={(patch) => update(index, patch)} />
              <TextField label="Note" value={row.note ?? ""} disabled={disabled} onChange={(note) => update(index, { note })} />
              <RupeeField
                label="Monthly income before the workshop"
                value={String(row.monthlyIncomeBefore ?? "")}
                disabled={disabled}
                onChange={(monthlyIncomeBefore) => update(index, { monthlyIncomeBefore })}
              />
              <RupeeField
                label="Monthly income now"
                value={String(row.monthlyIncomeNow ?? "")}
                disabled={disabled}
                onChange={(monthlyIncomeNow) => update(index, { monthlyIncomeNow })}
              />
              {disabled ? null : (
                <ActionGroup align="end" className="sm:col-span-2">
                  <button type="button" className="field-button-secondary" onClick={() => onChange(rows.filter((_, at) => at !== index))}>
                    <Trash2 className="h-4 w-4" aria-hidden />
                    Remove
                  </button>
                </ActionGroup>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-ink-500">None recorded.</p>
      )}
      {disabled ? null : (
        <ActionGroup align="start">
          <button type="button" className="field-button-secondary" onClick={() => onChange([...rows, blank])}>
            <Plus className="h-4 w-4" aria-hidden />
            Add an artisan
          </button>
        </ActionGroup>
      )}
    </div>
  );
}
