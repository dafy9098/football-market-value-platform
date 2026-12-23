import { Help } from "@/components/help"
import type { FcRatings } from "@/lib/api"

const AXES: [keyof FcRatings, string][] = [
  ["pace", "Pace"],
  ["shooting", "Shooting"],
  ["passing", "Passing"],
  ["dribbling", "Dribbling"],
  ["defending", "Defending"],
  ["physical", "Physical"],
]

export function SkillRadar({ ratings }: { ratings: FcRatings }) {
  const c = 130
  const r = 84
  const pt = (i: number, f: number) => {
    const a = (Math.PI * 2 * i) / AXES.length - Math.PI / 2
    return [c + Math.cos(a) * r * f, c + Math.sin(a) * r * f] as const
  }
  const poly = (f: (i: number) => number) =>
    AXES.map((_, i) => pt(i, f(i)).join(",")).join(" ")
  return (
    <section className="rounded-[20px] bg-tile p-3">
      <div className="flex flex-col gap-2.5 rounded-[14px] bg-panel px-5 py-[18px]">
        <div className="flex items-center gap-2.5">
          <h2 className="display text-[30px]">Skill Profile</h2>
          <Help
            label="About skill ratings"
            title="About Skill Ratings"
            align="right"
          >
            These are EA FC 26 game ratings, not match statistics. Players are
            linked to Transfermarkt by name plus club or age, and only when the
            match is unique, so some players have no profile. Display only; the
            model does not use them.
          </Help>
        </div>
        <svg
          viewBox="0 0 260 260"
          role="img"
          aria-label={AXES.map(([k, l]) => `${l} ${ratings[k]}`).join(", ")}
          className="mx-auto w-full max-w-[300px]"
        >
          {[0.25, 0.5, 0.75, 1].map((f) => (
            <polygon
              key={f}
              points={poly(() => f)}
              fill="none"
              stroke="#d8d8d4"
            />
          ))}
          <polygon
            points={poly((i) => Number(ratings[AXES[i][0]]) / 100)}
            fill="#c8f135"
            fillOpacity={0.75}
            stroke="#111111"
            strokeWidth={2}
          />
          {AXES.map(([k, label], i) => {
            const [x, y] = pt(i, 1.2)
            return (
              <text
                key={k}
                x={x}
                y={y}
                textAnchor="middle"
                dominantBaseline="middle"
                fontSize="11"
                fill="#111111"
              >
                {label} {String(ratings[k])}
              </text>
            )
          })}
        </svg>
        <p className="text-[13px] text-muted">EA FC 26 game ratings</p>
      </div>
    </section>
  )
}
