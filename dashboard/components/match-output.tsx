import { Help } from "@/components/help"
import type { RecentForm } from "@/lib/api"

const rate = (v: number | null) => (v == null ? "—" : v.toFixed(2))

export function MatchOutput({
  recent,
  wide = false,
}: {
  recent: RecentForm | null
  wide?: boolean
}) {
  const tiles: [string, string][] = recent
    ? [
        ["Goals Per 90", rate(recent.goals_per_90)],
        ["Assists Per 90", rate(recent.assists_per_90)],
        ["Minutes", recent.minutes.toLocaleString("en-GB")],
        ["Games", String(recent.games)],
      ]
    : []
  return (
    <section
      className={
        wide ? "rounded-[20px] bg-panel" : "rounded-[20px] bg-tile p-3"
      }
    >
      <div className="flex flex-col gap-2.5 rounded-[14px] bg-panel px-5 py-[18px]">
        <div className="flex items-center gap-2.5">
          <h2 className="display text-[30px]">Match Output</h2>
          <Help
            label="About match output"
            title="About Match Output"
            align="right"
          >
            Totals over the 365 days before the latest valuation date. Per 90
            rates are shown only from 450 minutes, because fewer minutes make
            them swing too much. This is display only; the model does not use
            these numbers.
          </Help>
        </div>
        {recent ? (
          <div
            className={`grid grid-cols-2 gap-2.5 ${wide ? "sm:grid-cols-4" : ""}`}
          >
            {tiles.map(([k, v]) => (
              <div key={k} className="rounded-[12px] bg-tile px-3.5 py-3">
                <div className="text-[13px] text-muted">{k}</div>
                <div className="display text-[28px]">{v}</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-[15px] text-muted">
            No matches in the last 365 days.
          </p>
        )}
      </div>
    </section>
  )
}
