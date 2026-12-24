import { Help } from "@/components/help"
import type { FcRatings } from "@/lib/api"

function Pips({ value, label }: { value: number; label: string }) {
  return (
    <span
      role="img"
      aria-label={`${label} ${value} of 5`}
      className="flex items-center gap-1.5"
    >
      {Array.from({ length: 5 }, (_, i) => (
        <span
          key={i}
          className={`h-3 w-3 rounded-full border-[1.5px] border-ink ${i < value ? "bg-rise" : "bg-panel"}`}
        />
      ))}
    </span>
  )
}

function Chips({ items }: { items: string[] }) {
  return (
    <span className="flex flex-wrap justify-end gap-1.5">
      {items.map((t) => (
        <span
          key={t}
          className="rounded-full bg-tile px-2.5 py-0.5 text-[13px]"
        >
          {t}
        </span>
      ))}
    </span>
  )
}

export function PlayStyle({ ratings }: { ratings: FcRatings }) {
  const tiles: [string, number | null][] = [
    ["Overall", ratings.overall],
    ["Potential", ratings.potential],
  ]
  const rows: [string, React.ReactNode][] = []
  if (ratings.skill_moves != null)
    rows.push([
      "Skill Moves",
      <Pips key="sm" value={ratings.skill_moves} label="Skill moves" />,
    ])
  if (ratings.weak_foot != null)
    rows.push([
      "Weak Foot",
      <Pips key="wf" value={ratings.weak_foot} label="Weak foot" />,
    ])
  if (ratings.preferred_foot)
    rows.push(["Preferred Foot", ratings.preferred_foot])
  if (ratings.work_rate) rows.push(["Work Rate", ratings.work_rate])
  if (ratings.positions.length)
    rows.push(["Positions", <Chips key="pos" items={ratings.positions} />])
  if (ratings.traits.length)
    rows.push(["Traits", <Chips key="tr" items={ratings.traits} />])
  const showTiles = tiles.some(([, v]) => v != null)
  if (!showTiles && !rows.length) return null
  return (
    <section className="rounded-[20px] bg-tile p-3">
      <div className="flex flex-col gap-3 rounded-[14px] bg-panel px-5 py-[18px]">
        <div className="flex items-center gap-2.5">
          <h2 className="display text-[30px]">Play Style</h2>
          <Help label="About play style" title="About Play Style" align="right">
            EA FC 26 game data: overall and potential ratings, star ratings for
            skill moves and weak foot, and the traits the game gives the player.
            It describes how the player is modelled in the game, not match
            statistics. Display only; the model does not use it.
          </Help>
        </div>
        {showTiles && (
          <div className="grid grid-cols-2 gap-2.5">
            {tiles.map(([k, v]) => (
              <div key={k} className="rounded-[12px] bg-tile px-3.5 py-3">
                <div className="text-[13px] text-muted">{k}</div>
                <div className="display text-[28px]">{v ?? "—"}</div>
              </div>
            ))}
          </div>
        )}
        <div className="flex flex-col gap-2.5">
          {rows.map(([k, v]) => (
            <div
              key={k}
              className="flex items-center justify-between gap-3 border-t border-[#efefec] pt-2.5 text-[15px]"
            >
              <span className="text-muted">{k}</span>
              <span className="text-right font-semibold">{v}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
