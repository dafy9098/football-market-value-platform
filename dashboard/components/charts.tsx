"use client"

import {
  useState,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
} from "react"
import type { AgePoint, Valuation } from "@/lib/api"
import { dateLabel, euroShort } from "@/lib/api"

const W = 640
const H = 220

type Swatch = "line" | "dash" | "band" | "dot" | "lime"

function Legend({
  items,
}: {
  items: { label: string; kind: Swatch; color?: string }[]
}) {
  return (
    <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-[#2b2b29]">
      {items.map((i) => (
        <li key={i.label} className="flex items-center gap-2">
          <svg width="22" height="12" aria-hidden="true">
            {i.kind === "band" ? (
              <rect width="22" height="12" rx="3" fill="var(--tile)" />
            ) : i.kind === "dot" || i.kind === "lime" ? (
              <circle
                cx="11"
                cy="6"
                r="5"
                fill={
                  i.kind === "lime" ? "var(--rise)" : (i.color ?? "var(--ink)")
                }
                stroke="var(--ink)"
                strokeWidth="1.5"
              />
            ) : (
              <line
                x1="0"
                x2="22"
                y1="6"
                y2="6"
                stroke={i.color ?? "var(--ink)"}
                strokeWidth="2"
                vectorEffect="non-scaling-stroke"
                strokeDasharray={i.kind === "dash" ? "5 4" : undefined}
              />
            )}
          </svg>
          {i.label}
        </li>
      ))}
    </ul>
  )
}

/** Pointer, touch and keyboard scrubbing over a list of x positions (svg units). */
function useScrub(xs: number[]) {
  const [idx, setIdx] = useState<number | null>(null)
  const nearest = (e: PointerEvent) => {
    const r = (e.currentTarget as SVGSVGElement).getBoundingClientRect()
    const sx = ((e.clientX - r.left) / r.width) * W
    let best = 0
    for (let i = 1; i < xs.length; i++)
      if (Math.abs(xs[i] - sx) < Math.abs(xs[best] - sx)) best = i
    return best
  }
  const handlers = {
    onPointerMove: (e: PointerEvent) => setIdx(nearest(e)),
    onPointerDown: (e: PointerEvent) => setIdx(nearest(e)),
    onPointerLeave: (e: PointerEvent) => {
      if (e.pointerType === "mouse") setIdx(null)
    },
    onFocus: () => setIdx((i) => i ?? xs.length - 1),
    onBlur: () => setIdx(null),
    onKeyDown: (e: KeyboardEvent) => {
      const last = xs.length - 1
      if (e.key === "ArrowLeft") setIdx((i) => Math.max(0, (i ?? last) - 1))
      else if (e.key === "ArrowRight")
        setIdx((i) => Math.min(last, (i ?? last) + 1))
      else if (e.key === "Home") setIdx(0)
      else if (e.key === "End") setIdx(last)
      else if (e.key === "Escape") setIdx(null)
      else return
      e.preventDefault()
    },
  }
  return { idx, handlers }
}

function Tip({
  x,
  y,
  children,
}: {
  x: number
  y: number
  children: ReactNode
}) {
  const left = (x / W) * 100
  return (
    <div
      role="status"
      className="pointer-events-none absolute z-10 min-w-[150px] rounded-xl bg-ink px-3 py-2 text-[13px] leading-snug text-white"
      style={{
        left: `${left}%`,
        top: `${Math.max(2, (y / H) * 100 - 6)}%`,
        transform:
          left > 60
            ? "translate(calc(-100% - 12px), -50%)"
            : "translate(12px, -50%)",
      }}
    >
      {children}
    </div>
  )
}

const HINT = "Hover, tap or use the arrow keys to read values."

export function ValueHistoryChart({
  valuations,
  predicted,
  rising,
}: {
  valuations: Valuation[]
  predicted: number | null
  rising: boolean
}) {
  const hasData = valuations.length >= 2
  const pts = valuations.map((v) => ({
    t: new Date(v.date).getTime(),
    v: v.market_value_eur,
    predicted: false,
  }))
  const last = pts[pts.length - 1]
  const predT = hasData ? last.t + 168 * 86_400_000 : 0 // median gap to the next valuation
  const all =
    hasData && predicted != null
      ? [...pts, { t: predT, v: predicted, predicted: true }]
      : pts
  const tMin = hasData ? pts[0].t : 0
  const tMax = hasData ? Math.max(...all.map((p) => p.t)) : 1
  const vMax = hasData ? Math.max(...all.map((p) => p.v)) * 1.08 : 1
  const x = (t: number) =>
    10 + ((t - tMin) / Math.max(tMax - tMin, 1)) * (W - 70)
  const y = (v: number) => H - 24 - (v / vMax) * (H - 44)
  const scrub = useScrub(all.map((p) => x(p.t)))
  if (!hasData) return null
  const path = pts
    .map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(1)} ${y(p.v).toFixed(1)}`)
    .join(" ")
  const first = new Date(tMin).getUTCFullYear()
  const at = scrub.idx != null ? all[scrub.idx] : null
  const prev = scrub.idx != null && scrub.idx > 0 ? all[scrub.idx - 1] : null
  return (
    <figure>
      <div className="relative">
        <svg
          {...scrub.handlers}
          tabIndex={0}
          viewBox={`0 0 ${W} ${H}`}
          className="block w-full touch-pan-y bg-[#fafaf8] focus-visible:outline-2 focus-visible:outline-ink"
          role="img"
          aria-label={`Market value history from ${first}, now ${euroShort(last.v)}${predicted != null ? `, predicted ${euroShort(predicted)}` : ""}. ${HINT}`}
        >
          {[0.5, 1].map((f) => (
            <line
              key={f}
              x1="10"
              x2={W - 60}
              y1={y((vMax / 1.08) * f)}
              y2={y((vMax / 1.08) * f)}
              stroke="var(--hair)"
            />
          ))}
          <path
            d={path}
            fill="none"
            stroke="var(--ink)"
            strokeWidth="2"
            vectorEffect="non-scaling-stroke"
            strokeLinejoin="round"
          />
          {predicted != null && (
            <>
              <path
                d={`M${x(last.t)} ${y(last.v)} L${x(predT)} ${y(predicted)}`}
                stroke="var(--ink)"
                strokeWidth="2"
                vectorEffect="non-scaling-stroke"
                strokeDasharray="7 6"
              />
              <circle
                cx={x(predT)}
                cy={y(predicted)}
                r="6.5"
                fill={rising ? "var(--rise)" : "var(--tile)"}
                stroke="var(--ink)"
                strokeWidth="2"
              />
            </>
          )}
          <circle cx={x(last.t)} cy={y(last.v)} r="4" fill="var(--ink)" />
          <text x="10" y={H - 6} fontSize="13" fill="var(--muted)">
            {first}
          </text>
          {at && (
            <>
              <line
                x1={x(at.t)}
                x2={x(at.t)}
                y1="6"
                y2={H - 24}
                stroke="var(--ink)"
                strokeDasharray="3 4"
              />
              <circle
                cx={x(at.t)}
                cy={y(at.v)}
                r="6"
                fill="var(--ink)"
                stroke="#fff"
                strokeWidth="2"
              />
            </>
          )}
        </svg>
        {at && (
          <Tip x={x(at.t)} y={y(at.v)}>
            <div className="font-semibold">{euroShort(at.v)}</div>
            <div className="text-white/75">
              {at.predicted ? "Predicted, about " : ""}
              {dateLabel(new Date(at.t).toISOString())}
            </div>
            {prev && (
              <div className="text-white/75">
                {at.v >= prev.v ? "Up" : "Down"}{" "}
                {Math.abs(Math.round((at.v / prev.v - 1) * 100))}% from the
                previous
              </div>
            )}
          </Tip>
        )}
      </div>
      <Legend
        items={[
          { label: "Transfermarkt valuation", kind: "line" },
          ...(predicted != null
            ? [
                { label: "Predicted path", kind: "dash" as const },
                { label: "Predicted next value", kind: "lime" as const },
              ]
            : []),
        ]}
      />
    </figure>
  )
}

export function AgeCurveChart({
  band,
  dots,
  label,
}: {
  band: AgePoint[]
  dots: { age: number; value: number }[]
  label: string
}) {
  const ok = band.length >= 2
  const ages = band.map((b) => b.age)
  const aMin = ok ? Math.min(...ages) : 0
  const aMax = ok ? Math.max(...ages) : 1
  const lo = Math.log(
    Math.min(...band.map((b) => b.p25), ...dots.map((d) => d.value), 1e5)
  )
  const hi = Math.log(
    Math.max(...band.map((b) => b.p75), ...dots.map((d) => d.value)) * 1.1
  )
  const x = (a: number) =>
    14 + ((a - aMin) / Math.max(aMax - aMin, 1)) * (W - 28)
  const y = (v: number) => H - 22 - ((Math.log(v) - lo) / (hi - lo)) * (H - 40)
  const scrub = useScrub(band.map((b) => x(b.age)))
  if (!ok) return null
  const top = band.map((b) => `${x(b.age).toFixed(1)} ${y(b.p75).toFixed(1)}`)
  const bottom = [...band]
    .reverse()
    .map((b) => `${x(b.age).toFixed(1)} ${y(b.p25).toFixed(1)}`)
  const mid = band
    .map(
      (b, i) => `${i ? "L" : "M"}${x(b.age).toFixed(1)} ${y(b.p50).toFixed(1)}`
    )
    .join(" ")
  const at = scrub.idx != null ? band[scrub.idx] : null
  const mine = at
    ? dots.filter((d) => Math.abs(d.age - at.age) <= 0.5).slice(-1)[0]
    : undefined
  return (
    <figure>
      <div className="relative">
        <svg
          {...scrub.handlers}
          tabIndex={0}
          viewBox={`0 0 ${W} ${H}`}
          className="block w-full touch-pan-y bg-[#fafaf8] focus-visible:outline-2 focus-visible:outline-ink"
          role="img"
          aria-label={`Value by age against ${label} peers. ${HINT}`}
        >
          <path
            d={`M${top.join(" L")} L${bottom.join(" L")} Z`}
            fill="var(--tile)"
          />
          <path
            d={mid}
            fill="none"
            stroke="var(--muted)"
            strokeWidth="2"
            vectorEffect="non-scaling-stroke"
          />
          {dots.map((d, i) => (
            <circle
              key={i}
              cx={x(d.age)}
              cy={y(d.value)}
              r={i === dots.length - 1 ? 8 : 6}
              fill={i === dots.length - 1 ? "var(--rise)" : "var(--ink)"}
              stroke="var(--ink)"
              strokeWidth="2"
            />
          ))}
          <text x="14" y={H - 6} fontSize="13" fill="var(--muted)">
            Age {aMin}
          </text>
          <text
            x={W - 14}
            y={H - 6}
            fontSize="13"
            textAnchor="end"
            fill="var(--muted)"
          >
            Age {aMax}
          </text>
          {at && (
            <line
              x1={x(at.age)}
              x2={x(at.age)}
              y1="6"
              y2={H - 22}
              stroke="var(--ink)"
              strokeDasharray="3 4"
            />
          )}
        </svg>
        {at && (
          <Tip x={x(at.age)} y={y(at.p50)}>
            <div className="font-semibold">Age {at.age}</div>
            <div className="text-white/75">Peer median {euroShort(at.p50)}</div>
            <div className="text-white/75">
              Middle half {euroShort(at.p25)} to {euroShort(at.p75)}
            </div>
            <div className="text-white/75">
              {at.n.toLocaleString("en-GB")} peers
            </div>
            {mine && (
              <div className="font-semibold">
                This player: {euroShort(mine.value)}
              </div>
            )}
          </Tip>
        )}
      </div>
      <Legend
        items={[
          { label: `Middle half of ${label} peers`, kind: "band" },
          { label: "Peer median", kind: "line", color: "var(--muted)" },
          { label: "This player over time", kind: "dot" },
          { label: "Latest valuation", kind: "lime" },
        ]}
      />
    </figure>
  )
}

const L = 46 // left padding for value labels
const B = 24 // bottom padding for year labels

function niceMax(v: number): number {
  const mag = 10 ** Math.floor(Math.log10(v))
  for (const m of [1, 2, 2.5, 5, 10]) if (m * mag >= v) return m * mag
  return 10 * mag
}

/** Several players' valuation histories on one value scale, with axes. */
export function MultiLineChart({
  series,
}: {
  series: { name: string; color: string; points: { t: number; v: number }[] }[]
}) {
  const all = series.flatMap((s) => s.points)
  const ok = all.length >= 2
  const tMin = ok ? Math.min(...all.map((p) => p.t)) : 0
  const tMax = ok ? Math.max(...all.map((p) => p.t)) : 1
  const vTop = ok ? niceMax(Math.max(...all.map((p) => p.v))) : 1
  const x = (t: number) =>
    L + ((t - tMin) / Math.max(tMax - tMin, 1)) * (W - L - 70)
  const y = (v: number) => H - B - (v / vTop) * (H - B - 12)
  const times = [...new Set(all.map((p) => p.t))].sort((a, b) => a - b)
  const scrub = useScrub(times.map(x))
  if (!ok) return null
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((f) => f * vTop)
  const y0 = new Date(tMin).getUTCFullYear()
  const y1 = new Date(tMax).getUTCFullYear()
  const step = y1 - y0 > 8 ? 2 : 1
  const years: number[] = []
  for (let yr = y0 + 1; yr <= y1; yr += step) years.push(yr)
  const tt = scrub.idx != null ? times[scrub.idx] : null
  // End labels sit at their line and only move down when they would overlap.
  const labelY: number[] = []
  let floor = -Infinity
  series
    .map((s, i) => ({ i, at: y(s.points[s.points.length - 1]?.v ?? 0) + 4 }))
    .sort((a, b) => a.at - b.at || a.i - b.i)
    .forEach(({ i, at }) => {
      floor = labelY[i] = Math.max(at, floor + 13)
    })
  const valueAt = (s: (typeof series)[number], t: number) => {
    const p = [...s.points].reverse().find((q) => q.t <= t)
    return p ? p.v : null
  }
  return (
    <figure>
      <div className="relative">
        <svg
          {...scrub.handlers}
          tabIndex={0}
          viewBox={`0 0 ${W} ${H}`}
          className="block w-full touch-pan-y bg-[#fafaf8] focus-visible:outline-2 focus-visible:outline-ink"
          role="img"
          aria-label={`Value history of the compared players. ${HINT}`}
        >
          {yTicks.map((v) => (
            <g key={v}>
              <line
                x1={L}
                x2={W - 8}
                y1={y(v)}
                y2={y(v)}
                stroke="var(--hair)"
                strokeWidth="1"
              />
              <text
                x={L - 6}
                y={y(v) + 4}
                textAnchor="end"
                fontSize="10"
                fill="var(--muted)"
              >
                {v === 0 ? "€0" : euroShort(v)}
              </text>
            </g>
          ))}
          {years.map((yr) => (
            <text
              key={yr}
              x={x(Date.UTC(yr, 0, 1))}
              y={H - 6}
              textAnchor="middle"
              fontSize="10"
              fill="var(--muted)"
            >
              {yr}
            </text>
          ))}
          {series.map((s, idx) => {
            const last = s.points[s.points.length - 1]
            if (!last) return null
            return (
              <g key={s.name}>
                <path
                  d={s.points
                    .map(
                      (p, i) =>
                        `${i ? "L" : "M"}${x(p.t).toFixed(1)} ${y(p.v).toFixed(1)}`
                    )
                    .join(" ")}
                  fill="none"
                  stroke={s.color}
                  strokeWidth="2"
                  vectorEffect="non-scaling-stroke"
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
                <circle cx={x(last.t)} cy={y(last.v)} r="4" fill={s.color} />
                <text
                  x={x(last.t) + 9}
                  y={labelY[idx]}
                  fontSize="11"
                  fontWeight="600"
                  fill="var(--ink)"
                >
                  {euroShort(last.v)}
                </text>
              </g>
            )
          })}
          {tt != null && (
            <>
              <line
                x1={x(tt)}
                x2={x(tt)}
                y1="6"
                y2={H - B}
                stroke="var(--ink)"
                strokeDasharray="3 4"
              />
              {series.map((s) => {
                const v = valueAt(s, tt)
                return v == null ? null : (
                  <circle
                    key={s.name}
                    cx={x(tt)}
                    cy={y(v)}
                    r="4.5"
                    fill={s.color}
                    stroke="#fff"
                    strokeWidth="2"
                  />
                )
              })}
            </>
          )}
        </svg>
        {tt != null && (
          <Tip x={x(tt)} y={20}>
            <div className="font-semibold">
              {dateLabel(new Date(tt).toISOString())}
            </div>
            {series.map((s) => {
              const v = valueAt(s, tt)
              return (
                <div key={s.name} className="flex items-center gap-2">
                  <span
                    aria-hidden="true"
                    className="size-2.5 flex-none rounded-full ring-1 ring-white"
                    style={{ background: s.color }}
                  />
                  <span className="truncate">{s.name}</span>
                  <span className="ml-auto font-semibold">
                    {v == null ? "—" : euroShort(v)}
                  </span>
                </div>
              )
            })}
          </Tip>
        )}
      </div>
      <Legend
        items={series.map((s) => ({
          label: s.name,
          kind: "line",
          color: s.color,
        }))}
      />
    </figure>
  )
}
