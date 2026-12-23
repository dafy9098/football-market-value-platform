import Link from "next/link"
import { Avatar } from "@/components/avatar"
import { excessPct, leagueName, pctLabel, type Player } from "@/lib/api"
import { euroShort } from "@/lib/api"

export function Panel({
  children,
  className = "",
}: {
  children: React.ReactNode
  className?: string
}) {
  return (
    <section className={`min-w-0 rounded-[20px] bg-panel p-5 ${className}`}>
      {children}
    </section>
  )
}

/** Heading of a panel: display title plus an optional "?" slot. */
export function PanelHead({
  title,
  help,
}: {
  title: string
  help?: React.ReactNode
}) {
  return (
    <div className="mb-2 flex items-center justify-between gap-2">
      <h2 className="display text-[30px]">{title}</h2>
      <span className="-mr-2.5">{help}</span>
    </div>
  )
}

export function FlagPill({ flag }: { flag: Player["flag"] }) {
  if (flag === "Rising")
    return (
      <span className="rounded-full bg-rise px-3.5 py-2 font-semibold text-ink">
        Rising
      </span>
    )
  if (flag === "Steady")
    return (
      <span className="rounded-full bg-tile px-3.5 py-2 font-semibold text-ink">
        Steady
      </span>
    )
  return null
}

export function GapPill({ excess }: { excess: number | null }) {
  const pct = excessPct(excess)
  if (pct == null) return <span className="text-muted">—</span>
  const up = pct > 0
  return (
    <span
      className={`inline-block rounded-full px-3 py-1.5 text-[15px] font-semibold ${
        up ? "bg-rise text-ink" : "bg-tile text-ink"
      }`}
    >
      {pctLabel(pct)}
    </span>
  )
}

export function PlayerTable({ players }: { players: Player[] }) {
  return (
    <div className="min-w-0 overflow-x-auto">
      <table className="w-full min-w-[520px] border-collapse text-left">
        <thead>
          <tr className="border-b-[1.5px] border-tile text-sm text-muted">
            <th className="px-3.5 py-3.5 font-normal">Player</th>
            <th className="px-3 py-3.5 text-right font-normal">Value Now</th>
            <th className="px-3 py-3.5 text-right font-normal">Predicted</th>
            <th className="px-3.5 py-3.5 text-right font-normal">
              Above Peers
            </th>
          </tr>
        </thead>
        <tbody>
          {players.map((p) => (
            <tr
              key={p.id}
              className="border-b border-[#efefec] last:border-0 hover:bg-canvas"
            >
              <td className="px-3.5 py-3">
                <Link
                  href={`/players/${p.id}`}
                  className="flex min-w-0 items-center gap-3"
                >
                  <Avatar name={p.name} src={p.image_url} size={44} />
                  <span className="min-w-0">
                    <span className="block truncate font-semibold">
                      {p.name}
                    </span>
                    <span className="block truncate text-sm text-muted">
                      {p.position}, {p.club}, {leagueName(p.league)}, {p.age}
                    </span>
                  </span>
                </Link>
              </td>
              <td className="px-3 py-3 text-right text-muted">
                {euroShort(p.latest_market_value_eur)}
              </td>
              <td className="px-3 py-3 text-right font-semibold">
                {p.predicted_value_eur != null
                  ? euroShort(p.predicted_value_eur)
                  : "—"}
              </td>
              <td className="px-3.5 py-3 text-right">
                <GapPill excess={p.excess_growth} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function StateBox({
  title,
  children,
}: {
  title: string
  children?: React.ReactNode
}) {
  return (
    <div role="status" className="rounded-[20px] bg-panel p-8">
      <div className="display text-[30px]">{title}</div>
      {children && (
        <div className="mt-2 max-w-xl text-[15px] leading-normal text-muted">
          {children}
        </div>
      )}
    </div>
  )
}

export function Tile({
  label,
  children,
  help,
  note,
}: {
  label: string
  children: React.ReactNode
  help?: React.ReactNode
  note?: string
}) {
  return (
    <div className="flex rounded-[20px] bg-tile p-3">
      <div className="flex-1 rounded-[14px] bg-panel px-[18px] py-4">
        <div className="flex items-center justify-between text-[15px] text-muted">
          {label}
          <span className="-my-3 -mr-3">{help}</span>
        </div>
        <div className="display mt-1.5 text-[40px] leading-[1.1]">
          {children}
        </div>
        {note && <p className="mt-1 text-[14px] text-muted">{note}</p>}
      </div>
    </div>
  )
}
