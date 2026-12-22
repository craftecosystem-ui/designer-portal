"use client";

import { useEffect, useState } from "react";

import { Toggle } from "@/components/ui/Toggle";
import { ApiError, apiFetch } from "@/lib/api";
import type { ConsentBasis } from "@/lib/questionnaire/enums";

export type ArtisanConsent = {
  artisanId: string;
  state: "GRANTED" | "REFUSED" | "NOT_RECORDED";
  basis?: ConsentBasis | null;
  source: string | null;
  recordedAt: string | null;
};

export type AnsweredBasis = Extract<ConsentBasis, "VERBAL_RECORDED" | "PRETICKED_UNCHANGED">;

export type ArtisanCreateConsent = {
  purpose: "EXTERNAL_PROCESSING";
  state: "GRANTED" | "REFUSED";
  basis: AnsweredBasis;
};

export const ARTISAN_CONSENT_LABEL = "Recordings may be transcribed";

export const ARTISAN_CONSENT_DESCRIPTION =
  "On by default. Switch off if the artisan does not want their recordings sent to a transcription or AI service.";

const CREATE_ON_FIELD = "externalProcessingConsent";
const CREATE_TOUCHED_FIELD = "externalProcessingConsentTouched";

export function answeredBasis(touched: boolean): AnsweredBasis {
  return touched ? "VERBAL_RECORDED" : "PRETICKED_UNCHANGED";
}

export function artisanConsentStatus(consent: Pick<ArtisanConsent, "state" | "basis" | "source" | "recordedAt">): string {
  if (consent.state !== "GRANTED" && consent.state !== "REFUSED") return "On by default";
  const when = consent.recordedAt
    ? new Date(consent.recordedAt).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })
    : null;
  if (consent.state === "GRANTED" && consent.basis === "PRETICKED_UNCHANGED") {
    return `Pre-ticked, unchanged${when ? ` · ${when}` : ""}`;
  }
  const head = consent.state === "GRANTED" ? "Agreed" : "Declined";
  const by = consent.source === "owner attestation" ? " · confirmed by the owner" : "";
  return `${head}${when ? ` on ${when}` : ""}${by}`;
}

export function artisanCreateConsent(on: boolean, touched: boolean): ArtisanCreateConsent {
  return { purpose: "EXTERNAL_PROCESSING", state: on ? "GRANTED" : "REFUSED", basis: answeredBasis(touched || !on) };
}

export function artisanCreateConsents(form: FormData): ArtisanCreateConsent[] {
  return [artisanCreateConsent(form.get(CREATE_ON_FIELD) !== "off", form.has(CREATE_TOUCHED_FIELD))];
}

export function ArtisanConsentCreateToggle({ onDirty }: { onDirty?: () => void }) {
  const [on, setOn] = useState(true);
  const [touched, setTouched] = useState(false);
  const answer = artisanCreateConsent(on, touched);
  return (
    <div className="grid gap-1 md:col-span-3">
      <Toggle
        label={ARTISAN_CONSENT_LABEL}
        description={ARTISAN_CONSENT_DESCRIPTION}
        status={artisanConsentStatus({ state: answer.state, basis: answer.basis, source: null, recordedAt: null })}
        checked={on}
        onChange={(next) => {
          setOn(next);
          setTouched(true);
          onDirty?.();
        }}
      />
      <input type="hidden" name={CREATE_ON_FIELD} value={on ? "on" : "off"} />
      {touched ? <input type="hidden" name={CREATE_TOUCHED_FIELD} value="1" /> : null}
    </div>
  );
}

export function ArtisanConsentToggle({ artisanId }: { artisanId: string }) {
  const [consent, setConsent] = useState<ArtisanConsent | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const path = `/artisans/${encodeURIComponent(artisanId)}/consent`;

  useEffect(() => {
    let cancelled = false;
    apiFetch<ArtisanConsent>(path)
      .then((answer) => {
        if (!cancelled) setConsent(answer);
      })
      .catch(() => {
        if (!cancelled) setError("Couldn't load recording consent.");
      });
    return () => {
      cancelled = true;
    };
  }, [path]);

  async function change(next: boolean) {
    setBusy(true);
    setError(null);
    try {
      setConsent(
        await apiFetch<ArtisanConsent>(path, {
          method: "POST",
          body: JSON.stringify({ state: next ? "GRANTED" : "REFUSED" })
        })
      );
    } catch (err) {
      const detail = err instanceof ApiError ? (err.payload as { detail?: unknown } | undefined)?.detail : null;
      setError(typeof detail === "string" ? detail : "Couldn't save. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-1 md:col-span-3">
      {consent ? (
        <Toggle
          label={ARTISAN_CONSENT_LABEL}
          description={ARTISAN_CONSENT_DESCRIPTION}
          status={artisanConsentStatus(consent)}
          checked={consent.state !== "REFUSED"}
          busy={busy}
          busyLabel="Saving…"
          onChange={(next) => void change(next)}
        />
      ) : null}
      {error ? (
        <p role="alert" className="text-xs text-error-600">
          {error}
        </p>
      ) : null}
    </div>
  );
}
