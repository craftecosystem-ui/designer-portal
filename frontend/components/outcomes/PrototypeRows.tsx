"use client";

import { CountField } from "@/components/outcomes/OutcomeInputs";
import { Toggle } from "@/components/ui/Toggle";
import type { OutcomePrototype, WorkshopOutcomes } from "@/lib/outcomes";

function units(value: string): number | null {
  return value === "" ? null : Number.parseInt(value, 10);
}

export function PrototypeRows({
  rows,
  options,
  disabled,
  onChange
}: {
  rows: OutcomePrototype[];
  options: WorkshopOutcomes["prototypeOptions"];
  disabled: boolean;
  onChange: (rows: OutcomePrototype[]) => void;
}) {
  if (!rows.length) return <p className="text-sm text-ink-500">No prototypes in the report yet.</p>;
  const codes = new Map(options.map((o) => [o.stageEntryId, o.code]));
  const update = (index: number, patch: Partial<OutcomePrototype>) =>
    onChange(rows.map((row, at) => (at === index ? { ...row, ...patch } : row)));
  return (
    <ul className="grid gap-2">
      {rows.map((row, index) => {
        const code = row.stageEntryId ? codes.get(row.stageEntryId) : undefined;
        return (
          <li
            key={row.stageEntryId ?? `${row.name}-${index}`}
            className="grid gap-3 rounded-md border border-line-200 bg-surface-50 p-3 sm:grid-cols-[minmax(0,1fr)_auto_10rem] sm:items-end"
          >
            <p className="min-w-0 text-sm font-medium text-ink-900">
              {code ? <span className="mr-1.5 tabular-nums text-ink-500">{code}</span> : null}
              {row.name}
            </p>
            <Toggle label="Adopted" checked={row.adopted} disabled={disabled} onChange={(adopted) => update(index, { adopted })} />
            <CountField
              label="Units made"
              value={row.unitsMade === null ? "" : String(row.unitsMade)}
              disabled={disabled}
              onChange={(value) => update(index, { unitsMade: units(value) })}
            />
          </li>
        );
      })}
    </ul>
  );
}
