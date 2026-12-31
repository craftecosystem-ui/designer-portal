export type StatedPrefill = {
  key: number;
  state?: string | null;
  district?: string | null;
  village?: string | null;
  source: string;
  keepsChosen?: boolean;
};

export type FilledPlace = { state: string; district: string; village: string };

export function placeAfterPrefill(held: FilledPlace, before: StatedPrefill | null, next: StatedPrefill, byHand = false): FilledPlace {
  if (next.keepsChosen && byHand) return held;
  const theirs = before ? statedPrefillValues(before) : {};
  const values = statedPrefillValues(next);
  const sameState = Boolean(theirs.state) && held.state === theirs.state && held.district === (theirs.district ?? "");
  const sameVillage = Boolean(theirs.village) && held.village === theirs.village;
  if (next.keepsChosen && held.state && !sameState) return { ...held, village: sameVillage ? "" : held.village };
  return {
    state: values.state ?? (sameState ? "" : held.state),
    district: values.state ? (values.district ?? "") : sameState ? "" : held.district,
    village: values.village ?? (sameVillage ? "" : held.village)
  };
}

export function stillAsFilled(held: FilledPlace, prefill: StatedPrefill | null): boolean {
  if (!prefill) return false;
  const theirs = statedPrefillValues(prefill);
  return held.state === (theirs.state ?? "") && held.district === (theirs.district ?? "") && held.village === (theirs.village ?? "");
}

export function statedPrefillValues(prefill: StatedPrefill): { state?: string; district?: string; village?: string } {
  const out: { state?: string; district?: string; village?: string } = {};
  const state = prefill.state?.trim();
  if (state) {
    out.state = state;
    const district = prefill.district?.trim();
    if (district) out.district = district;
  }
  const village = prefill.village?.trim();
  if (village) out.village = village;
  return out;
}
