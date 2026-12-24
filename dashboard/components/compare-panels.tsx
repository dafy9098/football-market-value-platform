import { Help } from "@/components/help"
import { Panel, PanelHead } from "@/components/ui-bits"
import {
  euroShort,
  excessPct,
  pctLabel,
  type FcRatings,
  type PlayerDetail,
  type PlayerProfile,
} from "@/lib/api"

export type Side = {
  player: PlayerDetail
  profile: PlayerProfile | null
  color: string
}

const AXES = [
  ["pace", "Pace"],
  ["shooting", "Shooting"],
  ["passing", "Passing"],
  ["dribbling", "Dribbling"],
  ["defending", "Defending"],
  ["physical", "Physical"],
] as const

const Dot = ({ color }: { color: string }) => (
  <span
    aria-hidden="true"
    style={{ background: color }}
    className="inline-block size-3 flex-none rounded-full"
  />
)

/** Percent change between the latest value and the last one at least a year older. */
function yearChange(p: PlayerDetail): number | null {
  const last = p.valuations[p.valuations.length - 1]
  if (!last) return null
  const cut = new Date(last.date).getTime() - 365 * 86_400_000
  const before = p.valuations
    .filter((v) => new Date(v.date).getTime() <= cut)
    .pop()
  if (!before || before.market_value_eur <= 0) return null
  return (last.market_value_eur / before.market_value_eur - 1) * 100
}

type Row = {
  label: string
  value: (s: Side) => number | null | undefined
  show?: (v: number, s: Side) => string
  best?: "high"
}

const GROUPS: { title: string; rows: Row[] }[] = [
  {
    title: "Value",
    rows: [
      {
        label: "Value Now",
        value: (s) => s.player.latest_market_value_eur,
        show: euroShort,
        best: "high",
      },
      {
        label: "Predicted Next Value",
        value: (s) => s.player.predicted_value_eur,
        show: euroShort,
        best: "high",
      },
      {
        label: "Growth Above Peers",
        value: (s) => excessPct(s.player.excess_growth),
        show: (v) => pctLabel(v),
        best: "high",
      },
      {
        label: "Change In 12 Months",
        value: (s) => yearChange(s.player),
        show: (v) => pctLabel(v),
        best: "high",
      },
      {
        label: "Highest Value Ever",
        value: (s) => s.player.peak_value_eur,
        show: euroShort,
        best: "high",
      },
      {
        label: "Value Rank In Own Peer Group",
        value: (s) => s.profile?.value_rank?.rank,
        show: (v, s) => `#${v} of ${s.profile?.value_rank?.peer_size}`,
      },
    ],
  },
  {
    title: "Last 365 Days",
    rows: [
      { label: "Games", value: (s) => s.profile?.recent?.games, best: "high" },
      {
        label: "Minutes",
        value: (s) => s.profile?.recent?.minutes,
        show: (v) => v.toLocaleString("en-GB"),
        best: "high",
      },
      { label: "Goals", value: (s) => s.profile?.recent?.goals, best: "high" },
      {
        label: "Assists",
        value: (s) => s.profile?.recent?.assists,
        best: "high",
      },
    ],
  },
  {
    title: "EA FC 26",
    rows: [
      {
        label: "Overall",
        value: (s) => s.profile?.ratings?.overall,
        best: "high",
      },
      {
        label: "Potential",
        value: (s) => s.profile?.ratings?.potential,
        best: "high",
      },
      {
        label: "Skill Moves",
        value: (s) => s.profile?.ratings?.skill_moves,
        show: (v) => `${v} of 5`,
        best: "high",
      },
      {
        label: "Weak Foot",
        value: (s) => s.profile?.ratings?.weak_foot,
        show: (v) => `${v} of 5`,
        best: "high",
      },
    ],
  },
]

export function HeadToHead({ sides }: { sides: Side[] }) {
  const groups = GROUPS.map((g) => ({
    ...g,
    rows: g.rows
      .map((row) => ({ row, values: sides.map((s) => row.value(s) ?? null) }))
      .filter(({ values }) => values.some((v) => v != null)),
  })).filter((g) => g.rows.length > 0)
  return (
    <Panel>
      <PanelHead
        title="Head To Head"
        help={
          <Help
            label="About head to head"
            title="About Head To Head"
            align="right"
          >
            The green cell is the highest number in the row. It is not marked
            when players are equal. Peer group rank is never marked, because
            each player is ranked in a different group. EA FC 26 rows are game
            ratings, not match statistics.
          </Help>
        }
      />
      <div className="overflow-x-auto">
        <table className="w-full min-w-[460px] border-collapse text-[15px]">
          <thead>
            <tr>
              <th scope="col" className="w-[34%]">
                <span className="sr-only">Measure</span>
              </th>
              {sides.map((s) => (
                <th
                  key={s.player.id}
                  scope="col"
                  className="px-2 pb-2 text-right font-semibold"
                >
                  <span className="inline-flex items-center gap-2">
                    <Dot color={s.color} />
                    {s.player.name}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          {groups.map((g) => (
            <tbody key={g.title}>
              <tr>
                <th
                  scope="colgroup"
                  colSpan={sides.length + 1}
                  className="display pt-4 pb-1.5 text-left text-[20px]"
                >
                  {g.title}
                </th>
              </tr>
              {g.rows.map(({ row, values }) => {
                const text = values.map((v, i) =>
                  v == null ? "—" : row.show ? row.show(v, sides[i]) : String(v)
                )
                const known = values.filter((v): v is number => v != null)
                // Compare what is displayed, so equal-looking cells count as a tie.
                const best = text[values.indexOf(Math.max(...known))]
                const single =
                  known.length > 1 &&
                  text.filter((t) => t === best).length === 1
                return (
                  <tr key={row.label} className="border-t border-[#efefec]">
                    <th
                      scope="row"
                      className="py-2 pr-3 text-left font-normal text-muted"
                    >
                      {row.label}
                    </th>
                    {text.map((t, i) => (
                      <td
                        key={sides[i].player.id}
                        className="py-1.5 pl-2 text-right font-semibold whitespace-nowrap"
                      >
                        <span
                          className={`inline-block rounded-full px-2.5 py-0.5 ${row.best && single && t === best ? "bg-rise" : ""}`}
                        >
                          {t}
                        </span>
                      </td>
                    ))}
                  </tr>
                )
              })}
            </tbody>
          ))}
        </table>
      </div>
    </Panel>
  )
}

type Rated = Side & { ratings: FcRatings }
const rated = (sides: Side[]): Rated[] =>
  sides.flatMap((s) =>
    s.profile?.ratings ? [{ ...s, ratings: s.profile.ratings }] : []
  )

function MissingNote({ sides }: { sides: Side[] }) {
  const names = sides
    .filter((s) => !s.profile?.ratings)
    .map((s) => s.player.name)
  if (!names.length) return null
  return (
    <p className="mt-3 text-sm text-muted">
      No EA FC 26 match for {names.join(" and ")}.
    </p>
  )
}

export function CompareRadar({ sides }: { sides: Side[] }) {
  const list = rated(sides)
  if (!list.length) return null
  const cx = 160
  const cy = 130
  const r = 92
  const pt = (i: number, f: number) => {
    const a = (Math.PI * 2 * i) / AXES.length - Math.PI / 2
    return [cx + Math.cos(a) * r * f, cy + Math.sin(a) * r * f] as const
  }
  const poly = (f: (i: number) => number) =>
    AXES.map((_, i) => pt(i, f(i)).join(",")).join(" ")
  return (
    <Panel>
      <PanelHead
        title="Skill Profile"
        help={
          <Help
            label="About skill ratings"
            title="About Skill Ratings"
            align="right"
          >
            EA FC 26 game ratings from 0 to 99, not match statistics. The
            further a shape reaches towards a corner, the higher that rating.
            Display only; the model does not use them.
          </Help>
        }
      />
      <div className="grid items-center gap-6 md:grid-cols-2">
        <svg
          viewBox="0 0 320 260"
          role="img"
          aria-label="Radar of six skill ratings; the table lists the same numbers"
          className="mx-auto w-full max-w-[420px]"
        >
          {[0.25, 0.5, 0.75, 1].map((f) => (
            <polygon
              key={f}
              points={poly(() => f)}
              fill="none"
              stroke="#d8d8d4"
            />
          ))}
          {list.map((s) => (
            <polygon
              key={s.player.id}
              points={poly((i) => s.ratings[AXES[i][0]] / 100)}
              fill={s.color}
              fillOpacity={0.14}
              stroke={s.color}
              strokeWidth={2.5}
              strokeLinejoin="round"
            />
          ))}
          {AXES.map(([k, label], i) => {
            const [x, y] = pt(i, 1.16)
            return (
              <text
                key={k}
                x={x}
                y={y}
                textAnchor={
                  i === 0 || i === 3 ? "middle" : i < 3 ? "start" : "end"
                }
                dominantBaseline="middle"
                fontSize="12"
                fill="#111111"
              >
                {label}
              </text>
            )
          })}
        </svg>
        <table className="w-full border-collapse text-[15px]">
          <thead>
            <tr>
              <th scope="col">
                <span className="sr-only">Skill</span>
              </th>
              {list.map((s) => (
                <th
                  key={s.player.id}
                  scope="col"
                  className="pb-2 pl-3 text-right font-semibold"
                >
                  <span className="inline-flex items-center gap-2">
                    <Dot color={s.color} />
                    {s.player.name}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {AXES.map(([k, label]) => (
              <tr key={k} className="border-t border-[#efefec]">
                <th
                  scope="row"
                  className="py-2 text-left font-normal text-muted"
                >
                  {label}
                </th>
                {list.map((s) => (
                  <td
                    key={s.player.id}
                    className="py-2 pl-3 text-right font-semibold"
                  >
                    {s.ratings[k]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <MissingNote sides={sides} />
    </Panel>
  )
}

export function CompareAttributes({ sides }: { sides: Side[] }) {
  const list = rated(sides)
  if (list.length < 2) return null
  const find = (s: Rated, group: string, name: string) =>
    s.ratings.attributes
      .find((g) => g.group === group)
      ?.items.find((i) => i.name === name)?.value ?? null
  const groups = new Map<string, string[]>()
  for (const s of list)
    for (const g of s.ratings.attributes) {
      const names = groups.get(g.group) ?? []
      for (const i of g.items) if (!names.includes(i.name)) names.push(i.name)
      groups.set(g.group, names)
    }
  if (!groups.size) return null
  return (
    <Panel>
      <PanelHead
        title="Attribute Breakdown"
        help={
          <Help label="About attributes" title="About Attributes" align="right">
            Each dot is one player on a scale from 0 to 99, so the space between
            dots is the gap between them. Numbers follow the same player order
            as the legend. EA FC 26 game ratings, not match statistics.
          </Help>
        }
      />
      <div className="mb-4 flex flex-wrap gap-x-5 gap-y-1 text-[15px] font-semibold">
        {list.map((s) => (
          <span key={s.player.id} className="inline-flex items-center gap-2">
            <Dot color={s.color} />
            {s.player.name}
          </span>
        ))}
      </div>
      <div className="grid gap-x-10 gap-y-6 lg:grid-cols-2">
        {[...groups].map(([group, names]) => (
          <div key={group} className="flex min-w-0 flex-col gap-1.5">
            <h3 className="display text-[20px]">{group}</h3>
            {names.map((name) => {
              const values = list.map((s) => find(s, group, name))
              const known = values.filter((v): v is number => v != null)
              const low = Math.min(...known)
              const high = Math.max(...known)
              return (
                <div
                  key={name}
                  className="grid grid-cols-[minmax(0,125px)_minmax(0,1fr)_auto] items-center gap-3 text-sm"
                >
                  <span className="truncate text-muted">{name}</span>
                  <span aria-hidden="true" className="relative mx-1.5 h-5">
                    <span className="absolute inset-x-0 top-1/2 h-px bg-hair" />
                    <span
                      className="absolute top-1/2 h-1 -translate-y-1/2 rounded-full bg-hair"
                      style={{ left: `${low}%`, width: `${high - low}%` }}
                    />
                    {values.map((v, i) =>
                      v == null ? null : (
                        <span
                          key={list[i].player.id}
                          className="absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-panel"
                          style={{ left: `${v}%`, background: list[i].color }}
                        />
                      )
                    )}
                  </span>
                  <span className="flex">
                    {values.map((v, i) => (
                      <span
                        key={list[i].player.id}
                        className={`w-7 text-right ${v != null && v === high && low !== high ? "font-bold" : "text-muted"}`}
                      >
                        <span className="sr-only">{list[i].player.name} </span>
                        {v ?? "—"}
                      </span>
                    ))}
                  </span>
                </div>
              )
            })}
          </div>
        ))}
      </div>
    </Panel>
  )
}
