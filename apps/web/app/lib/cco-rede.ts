/** "Rede em números": compact, validated view of the historical capability evidence. */
export const REDE_DAYS = ["2026-11-07", "2026-11-14", "2026-11-21"] as const;
export const CAPABILITY_IDS = ["regularity", "planned_observed", "recurrence", "trajectory", "irregularity", "financial", "safety", "demand"] as const;
export type CapabilityId = (typeof CAPABILITY_IDS)[number];

export type RedeDay = {
  date: string;
  intervals: number;
  acceptedPairs: number;
  validPairs: number;
  conflicting: number;
  shapeKm: number;
  chordKm: number;
  speedMaeKmh: number | null;
  speedMaeMps: number | null;
  referenceArrivals: number;
  matched: number;
  retainedAfterDrop20: number;
  ewtP95: number;
  supplyGroups: number;
  supplyP50: number;
  supplyP90: number;
  supplyP95: number;
};
export type RedeCapability = { id: CapabilityId; state: string; nextGate: string };
export type Rede = {
  kind: "network_in_numbers";
  days: RedeDay[];
  capabilities: RedeCapability[];
  source: string;
};

const SOURCE = "https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916";
const obj = (x: unknown): x is Record<string, unknown> => !!x && typeof x === "object" && !Array.isArray(x);
const count = (x: unknown): number => {
  if (typeof x !== "number" || !Number.isSafeInteger(x) || x < 0) throw Error("count");
  return x;
};
const real = (x: unknown): number => {
  if (typeof x !== "number" || !Number.isFinite(x) || x < 0) throw Error("metric");
  return x;
};

export function parseRede(v: unknown): Rede {
  if (!obj(v) || v.kind !== "historical_research_evidence" || v.schema_version !== 1 || v.window_minutes !== 90 || !Array.isArray(v.days) || v.days.length !== 3 || !Array.isArray(v.source_runs) || !v.source_runs.includes(SOURCE)) throw Error("scope");
  const days = v.days.map((d: unknown): RedeDay => {
    if (!obj(d) || typeof d.date !== "string" || !(REDE_DAYS as readonly string[]).includes(d.date) || !obj(d.movement) || !obj(d.replay) || !obj(d.ewt) || !obj(d.supply) || !obj(d.supply.observed_to_nominal_distribution) || !obj(d.supply.counts)) throw Error("day");
    const m = d.movement, r = d.replay, dist = d.supply.observed_to_nominal_distribution;
    const acceptedPairs = count(m.accepted_pairs), validPairs = count(m.valid_shape_progress_pairs), conflicting = count(m.conflicting_timestamps);
    const referenceArrivals = count(r.reference), matched = count(r.matched), retained = count(r.drop20_matched);
    if (validPairs > acceptedPairs || conflicting > acceptedPairs || matched > referenceArrivals || retained > matched) throw Error("denominator");
    const bus = obj(m.speed_unit_comparison) && obj(m.speed_unit_comparison.onibus) ? m.speed_unit_comparison.onibus : null;
    const p50 = real(dist.p50), p90 = real(dist.p90), p95 = real(dist.p95);
    if (p50 > p90 || p90 > p95) throw Error("distribution");
    return {
      date: d.date,
      intervals: count(d.intervals),
      acceptedPairs, validPairs, conflicting,
      shapeKm: real(m.shape_progress_km),
      chordKm: real(m.chord_km),
      speedMaeKmh: bus ? real(bus.mae_if_kmh) : null,
      speedMaeMps: bus ? real(bus.mae_if_mps) : null,
      referenceArrivals, matched, retainedAfterDrop20: retained,
      ewtP95: real(d.ewt.p95_minutes),
      supplyGroups: count(dist.n),
      supplyP50: p50, supplyP90: p90, supplyP95: p95,
    };
  });
  if (new Set(days.map(d => d.date)).size !== 3) throw Error("duplicate day");
  if (!obj(v.capabilities)) throw Error("capabilities");
  const raw = v.capabilities;
  const capabilities = CAPABILITY_IDS.map((id): RedeCapability => {
    const c = raw[id];
    if (!obj(c) || typeof c.state !== "string" || typeof c.next_gate !== "string" || c.state.length > 80 || c.next_gate.length > 200) throw Error("capability");
    return { id, state: c.state, nextGate: c.next_gate };
  });
  return { kind: "network_in_numbers", days, capabilities, source: SOURCE };
}

export type Tone = "ok" | "partial" | "blocked";
export function capabilityTone(state: string): Tone {
  if (state.startsWith("blocked")) return "blocked";
  if (state === "historical_supported" || state === "reference_agreement_supported") return "ok";
  return "partial";
}

export function redeTotals(days: RedeDay[]) {
  const sum = (f: (d: RedeDay) => number) => days.reduce((a, d) => a + f(d), 0);
  return {
    intervals: sum(d => d.intervals),
    shapeKm: sum(d => d.shapeKm),
    referenceArrivals: sum(d => d.referenceArrivals),
    matched: sum(d => d.matched),
    retained: sum(d => d.retainedAfterDrop20),
    acceptedPairs: sum(d => d.acceptedPairs),
    conflicting: sum(d => d.conflicting),
  };
}
