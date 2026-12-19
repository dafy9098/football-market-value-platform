"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { ChevronLeftIcon, ChevronRightIcon, SearchIcon } from "lucide-react"
import { ChangeValue } from "@/components/change-value"
import { FlagBadge } from "@/components/flag-badge"
import { PlayerAvatar } from "@/components/player-avatar"
import { StatCard } from "@/components/stat-card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/section"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  type Metrics,
  type PlayerPage,
  euro,
  leagueName,
  request,
} from "@/lib/api"

const PAGE_SIZE = 25

export default function PlayersPage() {
  const [search, setSearch] = useState("")
  const [query, setQuery] = useState("")
  const [offset, setOffset] = useState(0)
  const [page, setPage] = useState<PlayerPage | null>(null)
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [totalAll, setTotalAll] = useState<number | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    const timer = setTimeout(() => {
      setQuery(search.trim())
      setOffset(0)
    }, 300)
    return () => clearTimeout(timer)
  }, [search])

  useEffect(() => {
    request<Metrics>("/metrics")
      .then(setMetrics)
      .catch(() => undefined)
  }, [])

  useEffect(() => {
    let active = true
    const params = new URLSearchParams({
      limit: String(PAGE_SIZE),
      offset: String(offset),
    })
    if (query) params.set("search", query)
    request<PlayerPage>(`/players?${params}`)
      .then((result) => {
        if (!active) return
        setError("")
        setPage(result)
        if (!query) setTotalAll(result.total)
      })
      .catch((cause: unknown) => {
        if (active)
          setError(
            cause instanceof Error ? cause.message : "Could not load players."
          )
      })
    return () => {
      active = false
    }
  }, [query, offset])

  const total = page?.total ?? 0
  const from = total === 0 ? 0 : offset + 1
  const to = Math.min(offset + PAGE_SIZE, total)

  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 divide-x border-y lg:grid-cols-4">
        <StatCard
          label="Players in dataset"
          value={totalAll === null ? "…" : totalAll.toLocaleString("en")}
          note="with at least one valuation"
        />
        <StatCard
          label="Model"
          value={metrics?.model_name ?? "…"}
          note="trained on valuation history"
        />
        <StatCard
          label="MAE (log scale)"
          value={metrics ? metrics.mae_log.toFixed(3) : "…"}
          note={
            metrics?.persistence_baseline
              ? `no-change baseline: ${metrics.persistence_baseline.mae_log.toFixed(3)}`
              : "lower is better"
          }
        />
        <StatCard
          label="R²"
          value={metrics ? metrics.r2.toFixed(3) : "…"}
          note={
            metrics?.persistence_baseline
              ? `no-change baseline: ${metrics.persistence_baseline.r2.toFixed(3)}`
              : "higher is better"
          }
        />
      </div>

      <Card>
        <CardHeader className="gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div className="flex flex-col gap-1">
            <CardTitle>Players</CardTitle>
            <CardDescription>
              Latest Transfermarkt value vs. the model&apos;s prediction for the
              next valuation. “Rising” means the predicted growth is in the top
              15% of similar players (same position, age group and league tier),
              the model predicts an increase, and the value is at least €500k.
            </CardDescription>
          </div>
          <div className="relative w-full sm:w-64">
            <SearchIcon className="absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              aria-label="Search players"
              className="pl-8"
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search player"
              value={search}
            />
          </div>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {error ? (
            <p className="text-sm text-destructive" role="alert">
              {error}
            </p>
          ) : null}
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Player</TableHead>
                <TableHead className="hidden md:table-cell">Position</TableHead>
                <TableHead className="hidden lg:table-cell">Club</TableHead>
                <TableHead className="hidden lg:table-cell">League</TableHead>
                <TableHead className="text-right">Age</TableHead>
                <TableHead className="text-right">Latest value</TableHead>
                <TableHead className="text-right">Prediction</TableHead>
                <TableHead className="hidden text-right sm:table-cell">
                  Change
                </TableHead>
                <TableHead>Flag</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {page === null
                ? Array.from({ length: 8 }, (_, index) => (
                    <TableRow key={index}>
                      <TableCell colSpan={9}>
                        <Skeleton className="h-5 w-full" />
                      </TableCell>
                    </TableRow>
                  ))
                : page.items.map((player) => {
                    const change =
                      player.predicted_value_eur === null
                        ? null
                        : (player.predicted_value_eur -
                            player.latest_market_value_eur) /
                          Math.max(player.latest_market_value_eur, 1)
                    return (
                      <TableRow key={player.id}>
                        <TableCell className="font-medium">
                          <Link
                            className="flex items-center gap-2 hover:underline"
                            href={`/players/${player.id}`}
                          >
                            <PlayerAvatar
                              className="size-7 text-xs"
                              name={player.name}
                              src={player.image_url}
                            />
                            {player.name}
                          </Link>
                        </TableCell>
                        <TableCell className="hidden md:table-cell">
                          {player.position}
                        </TableCell>
                        <TableCell
                          className="hidden max-w-56 truncate lg:table-cell"
                          title={player.club}
                        >
                          {player.club}
                        </TableCell>
                        <TableCell className="hidden lg:table-cell">
                          {leagueName(player.league)}
                        </TableCell>
                        <TableCell className="text-right tabular-nums">
                          {player.age}
                        </TableCell>
                        <TableCell className="text-right tabular-nums">
                          {euro(player.latest_market_value_eur)}
                        </TableCell>
                        <TableCell className="text-right tabular-nums">
                          {player.predicted_value_eur === null
                            ? "–"
                            : euro(player.predicted_value_eur)}
                        </TableCell>
                        <TableCell className="hidden text-right sm:table-cell">
                          {change === null ? (
                            "–"
                          ) : (
                            <ChangeValue ratio={change} />
                          )}
                        </TableCell>
                        <TableCell>
                          <FlagBadge flag={player.flag} />
                        </TableCell>
                      </TableRow>
                    )
                  })}
              {page && page.items.length === 0 ? (
                <TableRow>
                  <TableCell className="text-muted-foreground" colSpan={9}>
                    No players match “{query}”.
                  </TableCell>
                </TableRow>
              ) : null}
            </TableBody>
          </Table>
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>
              {from.toLocaleString("en")}–{to.toLocaleString("en")} of{" "}
              {total.toLocaleString("en")}
            </span>
            <div className="flex gap-2">
              <Button
                aria-label="Previous page"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                size="icon-sm"
                variant="outline"
              >
                <ChevronLeftIcon />
              </Button>
              <Button
                aria-label="Next page"
                disabled={offset + PAGE_SIZE >= total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
                size="icon-sm"
                variant="outline"
              >
                <ChevronRightIcon />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
