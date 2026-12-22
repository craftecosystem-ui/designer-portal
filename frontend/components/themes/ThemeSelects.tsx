"use client";

import { SearchableMultiSelect, SearchableSelect } from "@/components/ui/SearchableSelect";

export type ThemeOption = { value: string; label: string; hint?: string };

export type ThemeSearch = { term: string; onSearch: (term: string) => void; pending: boolean; truncated: boolean };

type Common = {
  options: ThemeOption[];
  search: ThemeSearch;
  placeholder: string;
  emptyLabel: string;
  ariaLabel: string;
  truncatedNote: string;
};

export function ThemeSearchSelect({
  value,
  onChange,
  clearable = false,
  options,
  search,
  placeholder,
  emptyLabel,
  ariaLabel,
  truncatedNote
}: Common & { value: string; onChange: (value: string) => void; clearable?: boolean }) {
  return (
    <SearchableSelect
      value={value}
      onChange={onChange}
      options={options}
      serverQuery={{ value: search.term, onChange: search.onSearch, pending: search.pending, truncated: search.truncated }}
      capHint={search.truncated ? truncatedNote : undefined}
      searchable
      clearable={clearable}
      placeholder={placeholder}
      emptyLabel={emptyLabel}
      ariaLabel={ariaLabel}
    />
  );
}

export function ThemeSearchMultiSelect({
  values,
  onChange,
  options,
  search,
  placeholder,
  emptyLabel,
  ariaLabel,
  truncatedNote
}: Common & { values: string[]; onChange: (values: string[]) => void }) {
  return (
    <SearchableMultiSelect
      values={values}
      onChange={onChange}
      options={options}
      serverQuery={{ value: search.term, onChange: search.onSearch, pending: search.pending, truncated: search.truncated }}
      capHint={search.truncated ? truncatedNote : undefined}
      searchable
      placeholder={placeholder}
      emptyLabel={emptyLabel}
      ariaLabel={ariaLabel}
    />
  );
}
