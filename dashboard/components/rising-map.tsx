"use client";

import Link from "next/link";
import { useState } from "react";

export type MapPoint = { id: number; name: string; age: number; pct: number };

const W = 400;
const H = 300;
const PAD = { l: 8, r: 8, t: 12, b: 8 };

export function RisingMap({ points }: { points: MapPoint[] }) {
  const [hover, setHover] = useState<MapPoint | null>(null);
  if (points.length === 0) return null;
  const ages = points.map((p) => p.age);
  const aMin = Math.min(...ages);
  const aMax = Math.max(...ages);
  const yMin = Math.min(...points.map((p) => p.pct));
  const yMax = Math.max(...points.map((p) => p.pct));
  const yLo = Math.floor(yMin) - 1;
  const yHi = Math.ceil(yMax) + 1;
  // ages are whole numbers, so spread dots sideways a little to keep them visible
  const jitter = (id: number) => ((id % 7) - 3) * 0.11;
  const x = (a: number, id = 0) =>
    PAD.l +
    14 +
    ((a + jitter(id) - aMin) / Math.max(aMax - aMin, 1)) *
      (W - PAD.l - PAD.r - 28);
  const y = (v: number) =>
    H -
    PAD.b -
    12 -
    ((v - yLo) / Math.max(yHi - yLo, 1)) * (H - PAD.t - PAD.b - 24);

  return (
    <div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="block w-full bg-[#fafaf8]"
        role="group"
        aria-label="Rising players by age and growth above peers"
      >
        <line
          x1={PAD.l}
          y1={H - PAD.b}
          x2={W - PAD.r}
          y2={H - PAD.b}
          stroke="var(--ink)"
          strokeWidth="1.5"
        />
        <line
          x1={PAD.l}
          y1={PAD.t}
          x2={PAD.l}
          y2={H - PAD.b}
          stroke="var(--ink)"
          strokeWidth="1.5"
        />
        {points.map((p) => (
          <Link
            key={p.id}
            href={`/players/${p.id}`}
            aria-label={`${p.name}, age ${p.age}, ${p.pct.toFixed(0)}% above peers`}
          >
            <circle
              cx={x(p.age, p.id)}
              cy={y(p.pct)}
              r={hover?.id === p.id ? 8 : 4.5}
              fill="var(--rise)"
              stroke="var(--ink)"
              strokeWidth="1.5"
              onMouseEnter={() => setHover(p)}
              onMouseLeave={() => setHover(null)}
              onFocus={() => setHover(p)}
              onBlur={() => setHover(null)}
            />
          </Link>
        ))}
      </svg>
      <div className="mt-2 flex justify-between text-sm text-muted">
        <span>Age {aMin}</span>
        <span>
          Up: {yLo}% to {yHi}% above peers
        </span>
        <span>Age {aMax}</span>
      </div>
      <p className="mt-2 min-h-6 text-[15px]" aria-live="polite">
        {hover ? (
          <>
            <span className="font-semibold">{hover.name}</span>, age {hover.age}
            , {hover.pct.toFixed(0)}% above peers
          </>
        ) : (
          <span className="text-muted">
            Hover or focus a dot to see who it is.
          </span>
        )}
      </p>
    </div>
  );
}
