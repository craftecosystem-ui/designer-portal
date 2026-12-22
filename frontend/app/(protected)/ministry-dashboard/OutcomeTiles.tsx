"use client";

import { useCallback, useEffect, useState } from "react";
import { Check } from "lucide-react";

import { ApiErrorState } from "@/components/DeadEnd";
import { countNoun } from "@/lib/format";
import type { RegisterAttention } from "@/lib/ministryDashboard";
import { fetchOutcomeTiles, type OutcomeAttention, type OutcomeTilesSummary } from "@/lib/outcomes";
import { formatSanctionAmount } from "@/lib/sanctionOrders";

import { cardClass } from "./MinistryInsights";

const NUMBER = new Intl.NumberFormat("en-IN");

function percent(value: number | null, signed = false): string {
  if (value === null) return "—";
  const sign = signed && value > 0 ? "+" : "";
  return `${sign}${value.toLocaleString("en-IN", { maximumFractionDigits: 1 })}%`;
}

type Tile = { label: string; value: string; note: string; filter: OutcomeAttention };

function tilesOf(data: OutcomeTilesSummary): Tile[] {
  const { adoption, orders, events, income, followUps } = data;
  return [
    {
      label: "Adoption",
      value: percent(adoption.rate),
      note: `${adoption.adopted} of ${countNoun(adoption.workshops, "workshop")}`,
      filter: "outcomesAdopted"
    },
    { label: "Units made", value: NUMBER.format(data.unitsMade), note: "Since the workshops", filter: "outcomesUnits" },
    {
      label: "Orders",
      value: NUMBER.format(orders.count),
      note: formatSanctionAmount(String(orders.value ?? "0")) || "₹0.00",
      filter: "outcomesOrders"
    },
    {
      label: "Exhibitions and fairs",
      value: NUMBER.format(events.exhibitions + events.fairs),
      note: `${countNoun(events.exhibitions, "exhibition")} · ${countNoun(events.fairs, "fair")}`,
      filter: "outcomesEvents"
    },
    {
      label: "Income change",
      value: percent(income.medianChangePercent, true),
      note: `Median of ${countNoun(income.artisans, "artisan")}`,
      filter: "outcomesIncome"
    },
    {
      label: "Follow-ups overdue",
      value: NUMBER.format(followUps.overdue),
      note: `${NUMBER.format(followUps.due)} due · ${NUMBER.format(followUps.recorded)} recorded`,
      filter: "outcomesOverdue"
    }
  ];
}

export function OutcomeTiles({
  selected,
  onSelect
}: {
  selected: RegisterAttention | "";
  onSelect: (value: RegisterAttention | "") => void;
}) {
  const [data, setData] = useState<OutcomeTilesSummary | null>(null);
  const [failure, setFailure] = useState<unknown>(null);
  const [attempt, setAttempt] = useState(0);
  const retry = useCallback(() => setAttempt((value) => value + 1), []);

  useEffect(() => {
    let live = true;
    fetchOutcomeTiles()
      .then((result) => {
        if (!live) return;
        setData(result);
        setFailure(null);
      })
      .catch((error: unknown) => {
        if (live) setFailure(error);
      });
    return () => {
      live = false;
    };
  }, [attempt]);

  if (failure && !data) return <ApiErrorState error={failure} noun="outcomes" onRetry={retry} />;
  if (!data) return null;
  return (
    <section aria-labelledby="ministry-outcomes" className="mb-6">
      <h2 id="ministry-outcomes" className="font-display text-lg font-bold text-ink-900">
        After the workshops
      </h2>
      <p className="mb-3 mt-1 text-xs leading-5 text-ink-500">{data.scopeLabel}</p>
      <div role="group" aria-label="After the workshops" className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {tilesOf(data).map((tile) => {
          const on = selected === tile.filter;
          return (
            <button
              key={tile.label}
              type="button"
              aria-pressed={on}
              onClick={() => onSelect(on ? "" : tile.filter)}
              className={cardClass(on)}
            >
              <span className="flex w-full items-center gap-1.5 text-xs font-medium text-ink-500">
                {tile.label}
                {on ? <Check className="ml-auto h-4 w-4 text-ministry-700 dark:text-ministry-300" aria-hidden /> : null}
              </span>
              <span className="font-display text-2xl font-bold tabular-nums text-ink-900">{tile.value}</span>
              <span className="text-xs tabular-nums text-ink-500">{tile.note}</span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
