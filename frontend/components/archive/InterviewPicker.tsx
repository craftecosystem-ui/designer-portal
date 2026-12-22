"use client";

import { useEffect, useMemo, useState } from "react";

import { SearchableMultiSelect, type SelectOption } from "@/components/ui/SearchableSelect";
import { ARCHIVE_IDS_MAX } from "@/lib/archive/api";
import { ASK_COPY } from "@/lib/archive/copy";
import { formatDate } from "@/lib/format";
import { questionnaireApi, type Session } from "@/lib/questionnaire/api";

const OPTION_PAGE = 40;

function optionOf(session: Session): SelectOption {
  const when = session.sessionDate ?? session.startedAt;
  const hint = [session.workshop?.name, when ? formatDate(when) : null].filter(Boolean).join(" · ");
  return { value: session.id, label: session.title || session.questionnaire.title, hint: hint || undefined };
}

export function InterviewPicker({ values, onChange }: { values: string[]; onChange: (ids: string[]) => void }) {
  const [term, setTerm] = useState("");
  const [found, setFound] = useState<SelectOption[]>([]);
  const [pending, setPending] = useState(false);
  const [truncated, setTruncated] = useState(false);
  const [known, setKnown] = useState<Record<string, SelectOption>>({});

  useEffect(() => {
    let cancelled = false;
    setPending(true);
    const timer = window.setTimeout(() => {
      questionnaireApi
        .sessions(term.trim() ? { q: term.trim() } : {}, { limit: OPTION_PAGE })
        .then((page) => {
          if (cancelled) return;
          const options = page.items.map(optionOf);
          setKnown((current) => ({ ...current, ...Object.fromEntries(options.map((option) => [option.value, option])) }));
          setFound(options);
          setTruncated(Boolean(page.nextCursor) || page.capped);
        })
        .catch(() => {
          if (!cancelled) setFound([]);
        })
        .finally(() => {
          if (!cancelled) setPending(false);
        });
    }, 250);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [term]);

  const options = useMemo(() => {
    const ids = new Set(found.map((option) => option.value));
    const chosen = values.filter((id) => !ids.has(id) && known[id]).map((id) => known[id]);
    return [...chosen, ...found];
  }, [found, values, known]);

  return (
    <SearchableMultiSelect
      ariaLabel={ASK_COPY.pickInterviews}
      placeholder={ASK_COPY.pickInterviews}
      options={options}
      values={values}
      onChange={(next) => onChange(next.slice(0, ARCHIVE_IDS_MAX))}
      searchable
      serverQuery={{ value: term, onChange: setTerm, pending, truncated }}
      capHint={`Up to ${ARCHIVE_IDS_MAX}`}
      bulk={false}
    />
  );
}
