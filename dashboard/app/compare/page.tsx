import Link from "next/link"
import { Avatar } from "@/components/avatar"
import { MultiLineChart } from "@/components/charts"
import {
  CompareAttributes,
  CompareRadar,
  HeadToHead,
  type Side,
} from "@/components/compare-panels"
import { ComparePicker } from "@/components/compare-picker"
import { Help } from "@/components/help"
import { Panel, PanelHead, StateBox } from "@/components/ui-bits"
import {
  euroShort,
  excessPct,
  leagueName,
  pctLabel,
  tryJson,
  type PlayerDetail,
  type PlayerProfile,
} from "@/lib/api"
import type { SP } from "@/lib/query"

const COLORS = ["#111111", "#8a8a85", "#6f3fe8"]

export default async function Compare({
  searchParams,
}: {
  searchParams: Promise<SP>
}) {
  const sp = await searchParams
  const raw = Array.isArray(sp.ids) ? sp.ids[0] : sp.ids
  const ids = (raw ?? "")
    .split(",")
    .map(Number)
    .filter((n) => Number.isInteger(n) && n > 0)
    .slice(0, 3)
  const players = (
    await Promise.all(ids.map((id) => tryJson<PlayerDetail>(`/players/${id}`)))
  ).filter((p): p is PlayerDetail => p != null)
  const profiles = await Promise.all(
    players.map((p) => tryJson<PlayerProfile>(`/players/${p.id}/profile`))
  )
  const sides: Side[] = players.map((player, i) => ({
    player,
    profile: profiles[i],
    color: COLORS[i],
  }))
  const rates = profiles.map((f) => f?.recent ?? null)
  const hasRates = rates.some((r) => r?.goals_per_90 != null)
  const topRate = Math.max(
    0.01,
    ...rates.flatMap((r) => [r?.goals_per_90 ?? 0, r?.assists_per_90 ?? 0])
  )

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-wrap items-center gap-3">
        <h1 className="display text-[52px]">Compare Players</h1>
        <Help
          label="How does compare work?"
          title="How Does Compare Work?"
          accent
        >
          Pick up to three players. Cards show the same facts side by side, and
          the panels below compare value, recent output and EA FC 26 ratings.
          Add players from search here, or with Add To Compare on a player page.
        </Help>
        <div className="ml-auto">
          <ComparePicker ids={players.map((p) => p.id)} />
        </div>
      </header>

      {players.length === 0 ? (
        <StateBox title="No players to compare yet">
          Search for a player above to start.
        </StateBox>
      ) : (
        <>
          <section className="grid grid-cols-[repeat(auto-fit,minmax(260px,1fr))] gap-5">
            {players.map((p, i) => {
              const rest = players.filter((o) => o.id !== p.id).map((o) => o.id)
              return (
                <div key={p.id} className="rounded-[20px] bg-tile p-3">
                  <div className="flex flex-col gap-3 rounded-[14px] bg-panel px-5 py-[18px]">
                    <div className="flex items-center gap-3">
                      <Avatar name={p.name} src={p.image_url} size={56} />
                      <div className="min-w-0">
                        <Link
                          href={`/players/${p.id}`}
                          className="display block text-[28px] leading-[1.05] underline"
                        >
                          {p.name}
                        </Link>
                        <span className="text-sm text-muted">
                          {p.position}, {p.club}, {p.age}
                        </span>
                      </div>
                      <Link
                        href={
                          rest.length
                            ? `/compare?ids=${rest.join(",")}`
                            : "/compare"
                        }
                        aria-label={`Remove ${p.name}`}
                        className="ml-auto flex size-11 flex-none items-center justify-center text-xl"
                      >
                        ×
                      </Link>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <span
                        aria-hidden="true"
                        style={{ background: COLORS[i] }}
                        className="size-3 rounded-full"
                      />
                      <span
                        className={`rounded-full px-3.5 py-1.5 font-semibold ${p.flag === "Rising" ? "bg-rise" : "bg-tile"}`}
                      >
                        {p.flag ?? "No flag"}
                      </span>
                    </div>
                    <dl className="grid grid-cols-[1fr_auto] gap-x-3 gap-y-2 border-t border-[#efefec] pt-3 text-[15px]">
                      {[
                        ["Value Now", euroShort(p.latest_market_value_eur)],
                        [
                          "Predicted",
                          p.predicted_value_eur != null
                            ? euroShort(p.predicted_value_eur)
                            : "—",
                        ],
                        ["Above Peers", pctLabel(excessPct(p.excess_growth))],
                        ["League", leagueName(p.league)],
                      ].map(([k, v]) => (
                        <div key={k} className="contents">
                          <dt className="text-muted">{k}</dt>
                          <dd className="text-right font-semibold">{v}</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                </div>
              )
            })}
          </section>

          <Panel>
            <PanelHead
              title="Value History"
              help={
                <Help
                  label="About the comparison chart"
                  title="About The Comparison Chart"
                  align="right"
                >
                  Each line is one player’s Transfermarkt valuations over time,
                  on the same value scale.
                </Help>
              }
            />
            <MultiLineChart
              series={players.map((p, i) => ({
                name: p.name,
                color: COLORS[i],
                points: p.valuations.map((v) => ({
                  t: new Date(v.date).getTime(),
                  v: v.market_value_eur,
                })),
              }))}
            />
          </Panel>

          <HeadToHead sides={sides} />
          <CompareRadar sides={sides} />

          {hasRates && (
            <Panel>
              <PanelHead
                title="Goals And Assists Per 90"
                help={
                  <Help
                    label="About per 90 rates"
                    title="About Per 90 Rates"
                    align="right"
                  >
                    Last 365 days before the latest valuation date. A rate is
                    shown only from 450 minutes played. Display only; the model
                    does not use it.
                  </Help>
                }
              />
              <div className="flex flex-col gap-4">
                {players.map((p, i) => {
                  const r = rates[i]
                  return (
                    <div key={p.id} className="flex flex-col gap-1.5">
                      <div className="flex items-center gap-2 text-[15px] font-semibold">
                        <span
                          aria-hidden="true"
                          style={{ background: COLORS[i] }}
                          className="size-3 rounded-full"
                        />
                        {p.name}
                      </div>
                      {r?.goals_per_90 != null ? (
                        (
                          [
                            ["Goals", r.goals_per_90],
                            ["Assists", r.assists_per_90 ?? 0],
                          ] as const
                        ).map(([k, v]) => (
                          <div
                            key={k}
                            className="grid grid-cols-[64px_minmax(0,1fr)_44px] items-center gap-3 text-sm"
                          >
                            <span className="text-muted">{k}</span>
                            <span className="h-3 rounded-full bg-tile">
                              <span
                                className="block h-3 rounded-full"
                                style={{
                                  width: `${Math.max(2, (v / topRate) * 100)}%`,
                                  background: COLORS[i],
                                }}
                              />
                            </span>
                            <span className="text-right font-semibold">
                              {v.toFixed(2)}
                            </span>
                          </div>
                        ))
                      ) : (
                        <span className="text-sm text-muted">
                          Under 450 minutes in the last year.
                        </span>
                      )}
                    </div>
                  )
                })}
              </div>
            </Panel>
          )}

          <CompareAttributes sides={sides} />
        </>
      )}
    </div>
  )
}
