import { Help } from "@/components/help"
import { euroShort, type ClubSeason } from "@/lib/api"

function feeLabel(c: ClubSeason) {
  if (c.fee_eur != null) return euroShort(c.fee_eur)
  return c.fee_note ?? "—"
}

/** Match records with a club id that is not in the club list, mostly national teams. */
const clubLabel = (name: string) =>
  /^Club \d+$/.test(name) ? "National or unlisted team" : name

export function ClubHistory({
  clubs,
  wide = false,
}: {
  clubs: ClubSeason[]
  wide?: boolean
}) {
  return (
    <section
      className={
        wide ? "rounded-[20px] bg-panel" : "rounded-[20px] bg-tile p-3"
      }
    >
      <div className="flex flex-col gap-2.5 rounded-[14px] bg-panel px-5 py-[18px]">
        <div className="flex items-center gap-2.5">
          <h2 className="display text-[30px]">Club History</h2>
          <Help
            label="About club history"
            title="About Club History"
            align="right"
          >
            One row per club and season (July to June), from match records.
            Value is the valuation closest to the end of that season. Fee is the
            transfer fee into the club when one is recorded; free moves and
            loans look the same in the data, so they show as Free or loan.
          </Help>
        </div>
        {clubs.length === 0 ? (
          <p className="text-[15px] text-muted">
            No match records for this player.
          </p>
        ) : (
          <div
            tabIndex={0}
            role="region"
            aria-label="Club history, scrollable"
            className="max-h-[340px] overflow-y-auto rounded-[10px] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
          >
            <table className="w-full border-collapse text-[14px]">
              <thead className="sticky top-0 bg-panel text-left text-muted">
                <tr>
                  <th className="py-2 pr-2 font-medium">Season</th>
                  <th className="py-2 pr-2 font-medium">Club</th>
                  <th className="py-2 pr-2 text-right font-medium">Value</th>
                  <th className="py-2 pr-2 text-right font-medium">Fee</th>
                  <th className="py-2 text-right font-medium">G/A</th>
                </tr>
              </thead>
              <tbody>
                {clubs.map((c) => (
                  <tr
                    key={`${c.season}-${c.club}`}
                    className="border-t border-[#efefec]"
                  >
                    <td className="py-2 pr-2 whitespace-nowrap">{c.season}</td>
                    <td className="py-2 pr-2 font-semibold">
                      {clubLabel(c.club)}
                    </td>
                    <td className="py-2 pr-2 text-right whitespace-nowrap">
                      {c.value_eur != null ? euroShort(c.value_eur) : "—"}
                    </td>
                    <td className="py-2 pr-2 text-right whitespace-nowrap text-muted">
                      {feeLabel(c)}
                    </td>
                    <td className="py-2 text-right whitespace-nowrap">
                      {c.goals}/{c.assists}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  )
}
