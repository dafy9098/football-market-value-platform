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
}

export type PlayerPage = {
  items: Player[]
  total: number
  limit: number
  offset: number
}

export type Valuation = { date: string; market_value_eur: number }

export type PlayerDetail = Player & { valuations: Valuation[] }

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
  RU1: "Russian Premier League",
  SC1: "Scottish Premiership",
  TR1: "Turkish Süper Lig",
  UKR1: "Ukrainian Premier League",
}

export const leagueName = (code: string) => LEAGUES[code] ?? code

const eur = new Intl.NumberFormat("en", {
  style: "currency",
  currency: "EUR",
  maximumFractionDigits: 0,
})
export const euro = (value: number) => eur.format(value)

export function euroShort(value: number): string {
  const abs = Math.abs(value)
  if (abs >= 1_000_000)
    return `€${(value / 1_000_000).toFixed(abs >= 10_000_000 ? 0 : 1)}M`
  if (abs >= 1_000) return `€${Math.round(value / 1_000)}k`
  return `€${value}`
}

export function dateLabel(value: string): string {
  return new Intl.DateTimeFormat("en", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${value.slice(0, 10)}T00:00:00Z`))
}
