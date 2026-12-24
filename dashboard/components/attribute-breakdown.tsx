import { Help } from "@/components/help"
import { Panel, PanelHead } from "@/components/ui-bits"
import type { AttributeGroup } from "@/lib/api"

export function AttributeBreakdown({ groups }: { groups: AttributeGroup[] }) {
  if (!groups.length) return null
  return (
    <Panel>
      <PanelHead
        title="Attribute Breakdown"
        help={
          <Help label="About attributes" title="About Attributes" align="right">
            Detailed EA FC 26 attributes from 0 to 99, grouped like the game
            groups them. The longest bar in each group is the player&apos;s
            strongest attribute there. Goalkeeping appears only for goalkeepers.
            Game ratings, not match statistics; display only.
          </Help>
        }
      />
      <div className="grid gap-x-8 gap-y-5 sm:grid-cols-2 xl:grid-cols-3">
        {groups.map((g) => {
          const best = Math.max(...g.items.map((i) => i.value))
          return (
            <div key={g.group} className="flex min-w-0 flex-col gap-2">
              <h3 className="display text-[20px]">{g.group}</h3>
              {g.items.map((i) => (
                <div
                  key={i.name}
                  className="grid grid-cols-[minmax(0,130px)_minmax(0,1fr)_28px] items-center gap-2.5 text-[14px]"
                >
                  <span className="truncate text-muted">{i.name}</span>
                  <span
                    role="img"
                    aria-label={`${i.name} ${i.value} of 99`}
                    className="h-2.5 overflow-hidden rounded-full bg-tile"
                  >
                    <span
                      className={`block h-full rounded-full ${i.value === best ? "bg-ink" : "bg-rise"}`}
                      style={{ width: `${Math.min(100, i.value)}%` }}
                    />
                  </span>
                  <span className="text-right font-semibold">{i.value}</span>
                </div>
              ))}
            </div>
          )
        })}
      </div>
    </Panel>
  )
}
