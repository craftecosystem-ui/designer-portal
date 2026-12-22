import { OutcomeSection } from "@/components/outcomes/FollowUpForm";
import { formatDate } from "@/lib/format";
import type { ReportFollowUp } from "@/lib/outcomes";
import { formatSanctionAmount } from "@/lib/sanctionOrders";

export function reportLine(row: ReportFollowUp): string {
  return [
    row.product || "A product",
    row.adoptionLabel,
    row.unitsProduced !== null ? `${row.unitsProduced} made` : "",
    row.unitsSold !== null ? `${row.unitsSold} sold` : "",
    row.revenue ? formatSanctionAmount(String(row.revenue)) : "",
    row.ordersReceived !== null ? `${row.ordersReceived} orders` : ""
  ]
    .filter(Boolean)
    .join(" · ");
}

function ReportList({ rows }: { rows: ReportFollowUp[] }) {
  return (
    <ul className="grid gap-2 text-sm text-ink-700">
      {rows.map((row, index) => (
        <li key={`${row.product}-${row.followUpDate}-${index}`} className="rounded-md border border-line-200 bg-surface-50 px-3 py-2">
          <span className="block">{reportLine(row)}</span>
          {row.followUpDate ? <span className="text-xs text-ink-500">{formatDate(row.followUpDate)}</span> : null}
        </li>
      ))}
    </ul>
  );
}

export function ReportFollowUps({ rows, checkpoint }: { rows: ReportFollowUp[]; checkpoint: string }) {
  const here = rows.filter((row) => row.checkpoint === checkpoint);
  const other = rows.filter((row) => row.checkpoint === null);
  if (!here.length && !other.length) return null;
  return (
    <>
      {here.length ? (
        <OutcomeSection title="Recorded in the report">
          <ReportList rows={here} />
        </OutcomeSection>
      ) : null}
      {other.length ? (
        <OutcomeSection title="Other follow-ups in the report">
          <ReportList rows={other} />
        </OutcomeSection>
      ) : null}
    </>
  );
}
