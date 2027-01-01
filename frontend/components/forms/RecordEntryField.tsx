"use client";

import { useEffect, useState } from "react";

import { CappedListNotice } from "@/components/data/CappedListNotice";
import { LIST_PAGE_CEILING, listCut, type ListCut } from "@/components/data/cappedList";
import { mediaWorkshopIds } from "@/components/designworkshop/HeldPostNotice";
import { Field } from "@/components/FormControls";
import { CraftSelect } from "@/components/forms/CraftSelect";
import { FieldBlock } from "@/components/tasks/TaskPrimitives";
import { ComboBox, type DropdownOption } from "@/components/ui/Dropdown";
import { listAllPages } from "@/lib/listAllPages";
import { toolRowLabel } from "@/lib/toolArtisans";
import type { Artisan, MediaFile, ProductDocumentation, QuestionnaireInterview, ToolDocumentation, Workshop } from "@/lib/types";
import { WORKSHOP_OPTION_PAGE_SIZE, fieldWorkshopOptions } from "@/lib/workshopOptions";

export const LINK_TYPES: Array<{ value: string; label: string }> = [
  { value: "artisan", label: "Artisan" },
  { value: "workshop", label: "Workshop" },
  { value: "craft", label: "Craft" },
  { value: "tool", label: "Tool" },
  { value: "product", label: "Product" },
  { value: "process", label: "Process" },
  { value: "questionnaire", label: "Questionnaire" },
  { value: "media", label: "Miscellaneous Media" }
];

export const LINK_TYPE_LABEL = new Map(LINK_TYPES.map((t) => [t.value, t.label]));

type ProcessListItem = {
  id: string;
  name: string;
  product?: { productName?: string | null } | null;
  designWorkshopId?: string | null;
  createdAt?: string;
};

function sortRecent<T extends { createdAt?: string }>(items: T[]) {
  return [...items].sort((a, b) => (b.createdAt ?? "").localeCompare(a.createdAt ?? ""));
}

type EntryOptions = {
  options: DropdownOption[];
  cut: ListCut | null;
  filings?: ReadonlyMap<string, readonly string[]>;
};

function filedUnder(rows: ReadonlyArray<{ id: string; designWorkshopId?: string | null }>): Map<string, string[]> {
  return new Map(rows.map((row) => [row.id, row.designWorkshopId?.trim() ? [row.designWorkshopId.trim()] : []]));
}

async function loadEntryOptions(type: string): Promise<EntryOptions> {
  const params = { pageSize: LIST_PAGE_CEILING };
  switch (type) {
    case "artisan": {
      const page = await listAllPages<Artisan>("/artisans", params);
      return {
        options: sortRecent(page.items).map((x) => ({ value: x.id, label: `${x.name} · ${x.place}` })),
        cut: listCut(page, "artisans"),
        filings: filedUnder(page.items)
      };
    }
    case "workshop": {
      const page = await listAllPages<Workshop>("/workshops", { pageSize: WORKSHOP_OPTION_PAGE_SIZE });
      return {
        options: fieldWorkshopOptions(
          { kind: "ok", rows: page.items, total: page.total },
          { group: true, offPage: { mode: "refuse" } }
        ).options,
        cut: listCut(page, "workshops")
      };
    }
    case "craft": {
      return { options: [], cut: null };
    }
    case "tool": {
      const page = await listAllPages<ToolDocumentation>("/tools", params);
      return {
        options: sortRecent(page.items).map((x) => ({ value: x.id, label: toolRowLabel(x) })),
        cut: listCut(page, "tools"),
        filings: filedUnder(page.items)
      };
    }
    case "product": {
      const page = await listAllPages<ProductDocumentation>("/products", params);
      return {
        options: sortRecent(page.items).map((x) => ({ value: x.id, label: `${x.productName} · ${x.artisanName}` })),
        cut: listCut(page, "products"),
        filings: filedUnder(page.items)
      };
    }
    case "process": {
      const page = await listAllPages<ProcessListItem>("/processes", params);
      return {
        options: sortRecent(page.items).map((x) => ({
          value: x.id,
          label: x.product?.productName ? `${x.name} · ${x.product.productName}` : x.name
        })),
        cut: listCut(page, "processes"),
        filings: filedUnder(page.items)
      };
    }
    case "questionnaire": {
      const page = await listAllPages<QuestionnaireInterview>("/questionnaire/interviews", params);
      return {
        options: sortRecent(page.items).map((x) => ({ value: x.id, label: x.title?.trim() || "Untitled interview" })),
        cut: listCut(page, "interviews"),
        filings: filedUnder(page.items)
      };
    }
    case "media": {
      const page = await listAllPages<MediaFile>("/media", params);
      return {
        options: sortRecent(page.items).map((x) => {
          const tag = x.linkedRecordType?.trim()
            ? x.linkedRecordType.charAt(0).toUpperCase() + x.linkedRecordType.slice(1)
            : null;
          const name = x.originalFilename?.trim() || "Media";
          return { value: x.id, label: [name, x.mediaType, tag].filter(Boolean).join(" · ") };
        }),
        cut: listCut(page, "media files"),
        filings: new Map(page.items.map((x) => [x.id, mediaWorkshopIds(x)]))
      };
    }
    default:
      return { options: [], cut: null };
  }
}

export type RecordEntries = EntryOptions & { loading: boolean; failed: boolean };

const NO_ENTRIES: RecordEntries = { options: [], cut: null, loading: false, failed: false };

export function useRecordEntries(type: string): RecordEntries {
  const [loaded, setLoaded] = useState<RecordEntries & { type: string }>({ ...NO_ENTRIES, type: "" });
  useEffect(() => {
    if (!type) return;
    let cancelled = false;
    setLoaded({ ...NO_ENTRIES, type, loading: true });
    loadEntryOptions(type)
      .then((found) => {
        if (!cancelled) setLoaded({ ...NO_ENTRIES, ...found, type });
      })
      .catch(() => {
        if (!cancelled) setLoaded({ ...NO_ENTRIES, type, failed: true });
      });
    return () => {
      cancelled = true;
    };
  }, [type]);
  return loaded.type === type ? loaded : { ...NO_ENTRIES, loading: Boolean(type) };
}

export function RecordEntryField({
  type,
  value,
  onChange,
  entries,
  label
}: {
  type: string;
  value: string;
  onChange: (id: string) => void;
  entries: RecordEntries;
  label: string;
}) {
  if (!type) return null;
  if (type === "craft") {
    return (
      <FieldBlock label={label}>
        <CraftSelect name="linkedRecordId" ariaLabel="Linked craft" value={value} onChange={(id) => onChange(id)} />
      </FieldBlock>
    );
  }
  return (
    <Field label={label}>
      <ComboBox
        options={entries.options}
        value={value}
        onChange={onChange}
        placeholder={
          entries.loading
            ? "Loading…"
            : entries.failed
              ? "Couldn't load this list"
              : entries.options.length === 0
                ? "No entries for this type"
                : entries.cut
                  ? `Select one of these ${entries.options.length}`
                  : "Select an entry"
        }
        name="linkedRecordId"
      />
      <CappedListNotice cuts={[entries.cut]} />
    </Field>
  );
}
