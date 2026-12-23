"use client"

import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"
import { API_URL, euroShort, type PlayerPage } from "@/lib/api"

const KEY = "value-scout-compare"

export function ComparePicker({ ids }: { ids: number[] }) {
  const router = useRouter()
  const [q, setQ] = useState("")
  const [hits, setHits] = useState<PlayerPage["items"]>([])
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify(ids))
    } catch {
      /* ignore */
    }
  }, [ids])

  useEffect(() => {
    if (q.trim().length < 2) return
    const t = setTimeout(async () => {
      try {
        const r = await fetch(
          `${API_URL}/players?search=${encodeURIComponent(q)}&limit=6`
        )
        if (!r.ok) throw new Error()
        setHits((await r.json()).items)
        setFailed(false)
      } catch {
        setFailed(true)
      }
    }, 250)
    return () => clearTimeout(t)
  }, [q])

  const full = ids.length >= 3
  const shown = q.trim().length >= 2 ? hits : []
  return (
    <div className="relative min-w-[290px]">
      <label className="sr-only" htmlFor="cmp-search">
        Add a player
      </label>
      <input
        id="cmp-search"
        type="search"
        disabled={full}
        placeholder={
          full ? "Three players maximum" : "Add a player (up to 3)"
        }
        value={q}
        onChange={(e) => setQ(e.target.value)}
        className="min-h-11 w-full rounded-xl border-[1.5px] border-hair bg-panel px-4 text-[15px] disabled:cursor-not-allowed"
      />
      {(shown.length > 0 || failed) && (
        <ul className="absolute right-0 z-20 mt-1 w-full min-w-[280px] overflow-hidden rounded-2xl border-2 border-ink bg-panel">
          {failed && (
            <li className="px-4 py-3 text-sm text-muted">
              Search is unavailable right now.
            </li>
          )}
          {shown.map((h) => (
            <li key={h.id}>
              <button
                type="button"
                className="flex min-h-11 w-full cursor-pointer items-center justify-between gap-3 px-4 py-2.5 text-left text-[15px] hover:bg-canvas"
                onClick={() => {
                  setQ("")
                  setHits([])
                  router.push(
                    `/compare?ids=${[...ids.filter((i) => i !== h.id), h.id].slice(-3).join(",")}`
                  )
                }}
              >
                <span className="truncate font-semibold">{h.name}</span>
                <span className="flex-none text-muted">
                  {euroShort(h.latest_market_value_eur)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
