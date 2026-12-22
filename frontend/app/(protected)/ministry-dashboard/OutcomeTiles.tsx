"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/lib/api";
import { countNoun } from "@/lib/format";
import { fetchOutcomeTiles, type OutcomeTilesSummary } from "@/lib/outcomes";
import { formatSanctionAmount } from "@/lib/sanctionOrders";

const NUMBER = new Intl.NumberFormat("en-IN");

function percent(value: number | null, signed = false): string {
  if (value === null) return "—";
  const sign = signed && value > 0 ? "+" : "";
  return `${sign}${value.toLocaleString("en-IN", { maximumFractionDigits: 1 })}%`;
}

function tilesOf(data: OutcomeTilesSummary) {
  const { adoption, orders, events, income, followUps } = data;
  return [
    {
      label: "Adoption",
      value: percent(adoption.rate),
      note: `${adoption.adopted} of ${countNoun(adoption.workshops, "workshop")}`
    },
    { label: "Units made", value: NUMBER.format(data.unitsMade), note: "Since the workshops" },
    {
      label: "Orders",
      value: NUMBER.format(orders.count),
      note: formatSanctionAmount(String(orders.value ?? "0")) || "₹0.00"
    },
    {
      label: "Exhibitions and fairs",
      value: NUMBER.format(events.exhibitions + events.fairs),
      note: `${countNoun(events.exhibitions, "exhibition")} · ${countNoun(events.fairs, "fair")}`
    },
    {
      label: "Income change",
      value: percent(income.medianChangePercent, true),
      note: `Median of ${countNoun(income.artisans, "artisan")}`
    },
    {
      label: "Follow-ups overdue",
      value: NUMBER.format(followUps.overdue),
      note: `${NUMBER.format(followUps.due)} due · ${NUMBER.format(followUps.recorded)} recorded`
    }
  ];
}

export function OutcomeTiles() {
  const [data, setData] = useState<OutcomeTilesSummary | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchOutcomeTiles()
      .then((result) => {
        if (live) setData(result);
      })
      .catch((error) => {
        if (live) setProblem(error instanceof ApiError ? error.message : "The outcomes didn't load.");
      });
    return () => {
      live = false;
    };
  }, []);

  if (!data && !problem) return null;
  return (
    <section aria-labelledby="ministry-outcomes" className="mb-6">
      <h2 id="ministry-outcomes" className="mb-3 font-display text-lg font-bold text-ink-900">
        After the workshops
      </h2>
      {problem ? <p className="text-sm text-error-600">{problem}</p> : null}
      {data ? (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {tilesOf(data).map((tile) => (
            <div key={tile.label} className="panel p-4">
              <div className="text-xs font-medium text-ink-500">{tile.label}</div>
              <div className="mt-2 font-display text-2xl font-bold tabular-nums text-ink-900">{tile.value}</div>
              <div className="mt-1 text-xs tabular-nums text-ink-500">{tile.note}</div>
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}
