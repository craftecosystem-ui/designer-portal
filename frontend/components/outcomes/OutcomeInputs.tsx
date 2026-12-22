"use client";

import { useId } from "react";

import { formatSanctionAmount } from "@/lib/sanctionOrders";

const RUPEES = /^\d{0,12}(\.\d{0,2})?$/;
const DIGITS = /^\d{0,8}$/;

type FieldProps = {
  label: string;
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
  className?: string;
};

export function RupeeField({ label, value, onChange, disabled, className = "" }: FieldProps) {
  const id = useId();
  const grouped = Number(value) >= 1000 ? formatSanctionAmount(value) : "";
  return (
    <div className={`grid min-w-0 gap-1.5 ${className}`}>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      <div className="relative">
        <span aria-hidden className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-sm text-ink-500">
          ₹
        </span>
        <input
          id={id}
          className="field-input pl-7 tabular-nums"
          type="text"
          inputMode="decimal"
          autoComplete="off"
          placeholder="0.00"
          value={value}
          disabled={disabled}
          onChange={(event) => {
            const next = event.target.value.replace(/,/g, "").trim();
            if (RUPEES.test(next)) onChange(next);
          }}
        />
      </div>
      {grouped ? <p className="text-xs tabular-nums text-ink-500">{grouped}</p> : null}
    </div>
  );
}

export function CountField({ label, value, onChange, disabled, className = "" }: FieldProps) {
  const id = useId();
  return (
    <div className={`grid min-w-0 gap-1.5 ${className}`}>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      <input
        id={id}
        className="field-input tabular-nums"
        type="text"
        inputMode="numeric"
        autoComplete="off"
        placeholder="0"
        value={value}
        disabled={disabled}
        onChange={(event) => {
          const next = event.target.value.trim();
          if (DIGITS.test(next)) onChange(next);
        }}
      />
    </div>
  );
}

export function TextField({ label, value, onChange, disabled, className = "" }: FieldProps) {
  const id = useId();
  return (
    <div className={`grid min-w-0 gap-1.5 ${className}`}>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      <input
        id={id}
        className="field-input"
        type="text"
        value={value}
        maxLength={160}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}
