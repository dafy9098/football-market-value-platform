export type SP = Record<string, string | string[] | undefined>;

export type Query = {
  search: string;
  position: string;
  league: string;
  ageMin: number | null;
  ageMax: number | null;
  sort: string;
  page: number;
};

const one = (v: string | string[] | undefined) =>
  (Array.isArray(v) ? v[0] : v) ?? "";
const num = (v: string) =>
  v !== "" && Number.isFinite(Number(v)) ? Number(v) : null;

export function parseQuery(sp: SP, defaultSort: string): Query {
  return {
    search: one(sp.search),
    position: one(sp.position),
    league: one(sp.league),
    ageMin: num(one(sp.age_min)),
    ageMax: num(one(sp.age_max)),
    sort: one(sp.sort) || defaultSort,
    page: Math.max(1, Number(one(sp.page)) || 1),
  };
}

export function toApiParams(
  q: Query,
  extra: Record<string, string | number | undefined>,
): string {
  const p = new URLSearchParams();
  if (q.search) p.set("search", q.search);
  if (q.position) p.set("position", q.position);
  if (q.league) p.set("league", q.league);
  if (q.ageMin != null) p.set("age_min", String(q.ageMin));
  if (q.ageMax != null) p.set("age_max", String(q.ageMax));
  p.set("sort", q.sort);
  for (const [k, v] of Object.entries(extra))
    if (v !== undefined) p.set(k, String(v));
  return p.toString();
}

export function pageHref(basePath: string, q: Query, page: number): string {
  const p = new URLSearchParams();
  if (q.search) p.set("search", q.search);
  if (q.position) p.set("position", q.position);
  if (q.league) p.set("league", q.league);
  if (q.ageMin != null) p.set("age_min", String(q.ageMin));
  if (q.ageMax != null) p.set("age_max", String(q.ageMax));
  p.set("sort", q.sort);
  if (page > 1) p.set("page", String(page));
  return `${basePath}?${p.toString()}`;
}
