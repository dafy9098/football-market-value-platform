export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"

export type Flag = "Rising" | "Steady"

export type Player = {
  id: number
  name: string
  position: string
  club: string
  league: string
  age: number
  latest_market_value_eur: number
  image_url: string | null
  height_cm: number | null
  foot: string | null
  citizenship: string | null
  sub_position: string | null
  contract_expires: string | null
  peak_value_eur: number | null
  predicted_value_eur: number | null
  excess_growth: number | null
  flag: Flag | null
  peer_group: string | null
  peer_size: number | null
}

export type PlayerPage = {
  items: Player[]
  total: number
  limit: number
  offset: number
}

export type Valuation = { date: string; market_value_eur: number }
export type PlayerDetail = Player & { valuations: Valuation[] }

export type ClubSeason = {
  season: string
  club: string
  value_eur: number | null
  fee_eur: number | null
  fee_note: string | null
  games: number
  minutes: number
  goals: number
  assists: number
}

export type RecentForm = {
  games: number
  minutes: number
  goals: number
  assists: number
  goals_per_90: number | null
  assists_per_90: number | null
}

export type AttributeGroup = {
  group: string
  items: { name: string; value: number }[]
}

export type FcRatings = {
  pace: number
  shooting: number
  passing: number
  dribbling: number
  defending: number
  physical: number
  overall: number | null
  matched_by: string
  potential: number | null
  skill_moves: number | null
  weak_foot: number | null
  preferred_foot: string | null
  work_rate: string | null
  positions: string[]
  traits: string[]
  attributes: AttributeGroup[]
}

export type ValueRank = {
  rank: number
  peer_size: number
  top_percent: number
  peer_group: string
}

export type PlayerProfile = {
  player_id: number
  recent: RecentForm | null
  clubs: ClubSeason[]
  value_rank: ValueRank | null
  ratings: FcRatings | null
}

export type Meta = {
  data_as_of: string | null
  players_total: number
  players_scored: number
  rising_total: number
  model_version: string | null
  source: string
}

export type AgePoint = {
  age: number
  n: number
  p25: number
  p50: number
  p75: number
  share_up: number
  share_down: number
  median_change: number
}

export type RuleStats = {
  excess_vs_peers: number
  share_rose: number
  share_fell: number
}

export type Insights = {
  data_as_of: string | null
  age_curve: Record<string, AgePoint[]>
  model: null | {
    chosen_model: string
    folds: {
      fold: string
      final: boolean
      n_test: number
      persistence_mae: number
      models: Record<
        string,
        { mae: number; skill: number; r2_log_change: number }
      >
    }[]
    summary: Record<
      string,
      {
        mean_skill: number
        worst_skill: number
        folds_positive: number
        folds: number
      }
    >
    rising: {
      fold: string
      final: boolean
      rules: Record<string, RuleStats>
    }[]
    bootstrap: Record<string, { low: number; high: number }>
  }
}

export async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    next: { revalidate: 300 },
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail ?? `API request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}

/** Like getJson but returns null instead of throwing (optional data). */
export async function tryJson<T>(path: string): Promise<T | null> {
  try {
    return await getJson<T>(path)
  } catch {
    return null
  }
}

/**
 * Player profile with every list present. The API and the dashboard deploy separately and
 * responses are cached, so a profile can briefly arrive in an older shape.
 */
export async function getProfile(id: number): Promise<PlayerProfile | null> {
  const raw = await tryJson<PlayerProfile>(`/players/${id}/profile`)
  if (!raw) return null
  const r = raw.ratings
  return {
    ...raw,
    recent: raw.recent ?? null,
    clubs: raw.clubs ?? [],
    value_rank: raw.value_rank ?? null,
    ratings: r
      ? {
          ...r,
          positions: r.positions ?? [],
          traits: r.traits ?? [],
          attributes: r.attributes ?? [],
        }
      : null,
  }
}

const LEAGUES: Record<string, string> = {
  BE1: "Belgian Pro League",
  DK1: "Danish Superliga",
  ES1: "La Liga",
  FR1: "Ligue 1",
  GB1: "Premier League",
  GR1: "Greek Super League",
  IT1: "Serie A",
  L1: "Bundesliga",
  NL1: "Eredivisie",
  PO1: "Liga Portugal",
  RU1: "Russian Premier League",
  SC1: "Scottish Premiership",
  TR1: "Turkish Süper Lig",
  UKR1: "Ukrainian Premier League",
}
export const leagueName = (code: string) => LEAGUES[code] ?? code
export const LEAGUE_CODES = Object.keys(LEAGUES)
export const POSITIONS = ["Attack", "Midfield", "Defender", "Goalkeeper"]

export function euroShort(value: number): string {
  const abs = Math.abs(value)
  if (abs >= 1_000_000)
    return `€${(value / 1_000_000).toFixed(abs >= 10_000_000 ? 0 : 1)}m`
  if (abs >= 1_000) return `€${Math.round(value / 1_000)}k`
  return `€${value}`
}

/** excess_growth is a log difference; show it as a percentage. */
export function excessPct(excess: number | null): number | null {
  return excess == null ? null : (Math.exp(excess) - 1) * 100
}

export function pctLabel(value: number | null, digits = 0): string {
  if (value == null) return "—"
  const sign = value > 0 ? "+" : value < 0 ? "−" : ""
  return `${sign}${Math.abs(value).toFixed(digits)}%`
}

export function dateLabel(value: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${value.slice(0, 10)}T00:00:00Z`))
}

/** "Midfield | <=21 | top5" becomes "Midfield, 21 and under, Top 5 leagues". */
export function peerGroupLabel(group: string | null): string {
  if (!group) return "—"
  return group
    .split("|")
    .map((part) => part.trim())
    .map((part) => {
      if (part.startsWith("<=")) return `${part.slice(2)} and under`
      if (/^top5$/i.test(part)) return "Top 5 leagues"
      if (/^other$/i.test(part)) return "Other leagues"
      return part.replace(/^(\d+)-(\d+)$/, "$1 to $2")
    })
    .join(", ")
}

// Kept so older components that are not deleted yet still compile.
export type Prediction = {
  player_id: number
  player_name: string
  predicted_value_eur: number
  last_known_value_eur: number
  difference_eur: number
  is_undervalued: boolean
  flag: Flag
  excess_growth: number | null
  predicted_at: string
  model_version: string
}

export type Metrics = {
  model_name: string
  mae_log: number
  r2: number
  error_by_season: Record<string, number>
  persistence_baseline?: { mae_log: number; r2: number } | null
  beats_persistence?: boolean | null
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, init)
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail ?? `API request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}

export function predict(playerId: number): Promise<Prediction> {
  return request<Prediction>("/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ player_id: playerId }),
  })
}

const eur = new Intl.NumberFormat("en", {
  style: "currency",
  currency: "EUR",
  maximumFractionDigits: 0,
})
export const euro = (value: number) => eur.format(value)
