import Link from "next/link"
import { notFound } from "next/navigation"
import { AddToCompare } from "@/components/add-to-compare"
import { Avatar } from "@/components/avatar"
import { ClubHistory } from "@/components/club-history"
import { AttributeBreakdown } from "@/components/attribute-breakdown"
import { PlayStyle } from "@/components/play-style"
import { SkillRadar } from "@/components/skill-radar"
import { MatchOutput } from "@/components/match-output"
import { AgeCurveChart, ValueHistoryChart } from "@/components/charts"
import { Help } from "@/components/help"
import { Panel, PanelHead, StateBox, Tile } from "@/components/ui-bits"
import {
  dateLabel,
  euroShort,
  excessPct,
  getJson,
  getProfile,
  leagueName,
  pctLabel,
  peerGroupLabel,
  tryJson,
  type Insights,
  type Meta,
  type PlayerDetail,
} from "@/lib/api"

export default async function PlayerPage({
  params,
}: {
  params: Promise<{ id: string }>
}) {
  const { id } = await params
  let p: PlayerDetail
  try {
    p = await getJson<PlayerDetail>(`/players/${Number(id)}`)
  } catch (e) {
    if (e instanceof Error && /ditemukan|not found|404/.test(e.message))
      notFound()
    return (
      <StateBox title="Could not load this player">
        The data service did not answer. Reload in a moment.
      </StateBox>
    )
  }
  const [insights, meta, profile] = await Promise.all([
    tryJson<Insights>("/insights"),
    tryJson<Meta>("/meta"),
    getProfile(p.id),
  ])

  const pct = excessPct(p.excess_growth)
  const rising = p.flag === "Rising"
  const lastDate = p.valuations.length
    ? p.valuations[p.valuations.length - 1].date
    : null
  const asOf = new Date(meta?.data_as_of ?? lastDate ?? 0).getTime()
  const band =
    insights?.age_curve?.[p.position] ?? insights?.age_curve?.All ?? []
  const dots = p.valuations
    .filter(
      (_, i, a) =>
        a.length <= 24 ||
        i % Math.ceil(a.length / 24) === 0 ||
        i === a.length - 1
    )
    .map((v) => ({
      age:
        Math.round(
          (p.age -
            (asOf - new Date(v.date).getTime()) / (365.25 * 86_400_000)) *
            10
        ) / 10,
      value: v.market_value_eur,
    }))
    .filter((d) => d.age >= 16 && d.age <= 38)

  return (
    <div className="flex flex-col gap-5">
      <Link href="/" className="text-[15px] font-medium underline">
        Back To Rising Players
      </Link>

      <header className="flex flex-wrap items-center gap-5 rounded-[20px] bg-panel px-6 py-5">
        <Avatar name={p.name} src={p.image_url} size={96} />
        <div className="min-w-0">
          <h1 className="display text-[52px]">{p.name}</h1>
          <p className="text-muted">
            {p.position}, {p.club}, {leagueName(p.league)}, Age {p.age}
          </p>
        </div>
        <div className="ml-auto flex flex-wrap items-center gap-2.5">
          {p.flag && (
            <span
              className={`rounded-full px-[18px] py-2.5 font-semibold ${rising ? "bg-rise" : "bg-tile"}`}
            >
              {p.flag}
            </span>
          )}
          <Help
            label="Why this flag?"
            title="Why This Flag?"
            accent
            align="right"
          >
            Rising means the model expects growth beyond at least 85% of peers.
            Steady means it does not, or the player is outside the rule (value
            under €500k, or fewer than 20 peers). Players already near the €200m
            value ceiling rarely flag Rising, because there is little room left
            to grow.
          </Help>
          <AddToCompare id={p.id} />
        </div>
      </header>

      <section className="grid grid-cols-[repeat(auto-fit,minmax(220px,1fr))] gap-5">
        <Tile label="Value Now">{euroShort(p.latest_market_value_eur)}</Tile>
        <Tile
          label="Predicted Next Value"
          help={
            <Help
              label="How is the prediction made?"
              title="How Is The Prediction Made?"
              align="right"
            >
              A gradient-boosting model predicts the change in log value at the
              next Transfermarkt valuation (median gap about 168 days), from
              age, value trend, position, league and last-year playing time.
            </Help>
          }
        >
          {p.predicted_value_eur != null
            ? euroShort(p.predicted_value_eur)
            : "—"}
        </Tile>
        {profile?.value_rank && (
          <Tile
            label="Value Rank In Peer Group"
            note={`#${profile.value_rank.rank.toLocaleString("en-GB")} of ${profile.value_rank.peer_size.toLocaleString("en-GB")}, ${peerGroupLabel(profile.value_rank.peer_group)}`}
            help={
              <Help
                label="About value rank"
                title="About Value Rank"
                align="right"
              >
                Where the latest value sits among peers of the same position,
                age band and league tier. Rank 1 is the most valuable. A player
                can rank first here and still not flag Rising, because the flag
                is about expected growth, not current value.
              </Help>
            }
          >
            {`Top ${profile.value_rank.top_percent}%`}
          </Tile>
        )}
        <Tile label="Growth Above Peers">
          <span
            className={`inline-block rounded-full px-3.5 py-1 text-[36px] ${pct != null && pct > 0 && rising ? "bg-rise" : "bg-tile"}`}
          >
            {pctLabel(pct)}
          </span>
        </Tile>
      </section>

      <div className="flex flex-wrap items-start gap-5">
        <div className="flex min-w-0 flex-[1.4_1_480px] flex-col gap-5">
          <Panel>
            <PanelHead
              title="Value History"
              help={
                <Help
                  label="About valuation dates"
                  title="About Valuation Dates"
                  align="right"
                >
                  Transfermarkt updates values a few times a year, not daily.
                  The dashed line ends at the predicted next value, placed about
                  168 days after the latest one.
                </Help>
              }
            />
            <ValueHistoryChart
              valuations={p.valuations}
              predicted={p.predicted_value_eur}
              rising={rising}
            />
          </Panel>
          <Panel>
            <PanelHead
              title="Age Curve Against Peers"
              help={
                <Help
                  label="How to read the age curve"
                  title="How To Read The Age Curve"
                  align="right"
                >
                  The grey band shows where the middle half of players in this
                  position sit at each age. A player above the band is valued
                  higher than most peers of that age.
                </Help>
              }
            />
            <AgeCurveChart
              band={band}
              dots={dots}
              label={insights?.age_curve[p.position] ? p.position : "all"}
            />
          </Panel>
          {/* With game ratings the right column is long, so match data moves here. */}
          {profile?.ratings && <MatchOutput recent={profile.recent} wide />}
          {profile?.ratings && <ClubHistory clubs={profile.clubs} wide />}
        </div>

        <div className="flex min-w-0 flex-[1_1_300px] flex-col gap-5">
          <section className="rounded-[20px] bg-tile p-3">
            <div className="flex flex-col gap-2.5 rounded-[14px] bg-panel px-5 py-[18px]">
              <h2 className="display text-[30px]">
                Why {rising ? "Rising" : "This Flag"}
              </h2>
              <p className="text-[15px] leading-normal">
                Compared with peers of the same position, age band and league
                tier, the model expects{" "}
                {rising
                  ? "growth that beats at least 85% of them."
                  : "growth in line with them."}
              </p>
              {[
                ["Peer Group", peerGroupLabel(p.peer_group)],
                [
                  "Peers Compared",
                  p.peer_size != null ? String(p.peer_size) : "—",
                ],
                [
                  "Last Valuation",
                  p.valuations.length
                    ? dateLabel(p.valuations[p.valuations.length - 1].date)
                    : "—",
                ],
              ].map(([k, v]) => (
                <div
                  key={k}
                  className="flex justify-between gap-3 border-t border-[#efefec] pt-2.5 text-[15px]"
                >
                  <span className="text-muted">{k}</span>
                  <span className="text-right font-semibold">{v}</span>
                </div>
              ))}
            </div>
          </section>
          {profile?.ratings && <SkillRadar ratings={profile.ratings} />}
          {profile?.ratings && <PlayStyle ratings={profile.ratings} />}
          {profile && !profile.ratings && (
            <MatchOutput recent={profile.recent} />
          )}
          {profile && !profile.ratings && <ClubHistory clubs={profile.clubs} />}
        </div>
      </div>

      {profile?.ratings && (
        <AttributeBreakdown groups={profile.ratings.attributes} />
      )}
    </div>
  )
}
