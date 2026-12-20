"use client"

import Link from "next/link"
import { useParams } from "next/navigation"
import { useEffect, useMemo, useState } from "react"
import { ArrowLeftIcon } from "lucide-react"
import { CartesianGrid, Line, LineChart, XAxis, YAxis } from "recharts"
import { ChangeValue } from "@/components/change-value"
import { FlagBadge } from "@/components/flag-badge"
import { PlayerAvatar } from "@/components/player-avatar"
import { StatCard } from "@/components/stat-card"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/section"
import {
  type ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  type PlayerDetail,
  type Prediction,
  dateLabel,
  euro,
  euroShort,
  leagueName,
  predict,
  request,
} from "@/lib/api"

const DAY = 86_400_000
// Median time between two valuations in the training data (see docs/DESIGN.md, section 3).
const TYPICAL_GAP_DAYS = 168

const chartConfig = {
  value: { label: "Transfermarkt value", color: "var(--chart-1)" },
  predicted: { label: "Model prediction", color: "var(--chart-3)" },
} satisfies ChartConfig

export default function PlayerDetailPage() {
  const params = useParams<{ id: string }>()
  const playerId = Number(params.id)
  const [detail, setDetail] = useState<PlayerDetail | null>(null)
  const [prediction, setPrediction] = useState<Prediction | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    let active = true
    request<PlayerDetail>(`/players/${playerId}`)
      .then((result) => active && setDetail(result))
      .catch((cause: unknown) => {
        if (active)
          setError(
            cause instanceof Error ? cause.message : "Could not load player."
          )
      })
    predict(playerId)
      .then((result) => active && setPrediction(result))
      .catch((cause: unknown) => {
        if (active)
          setError(
            cause instanceof Error ? cause.message : "Prediction failed."
          )
      })
    return () => {
      active = false
    }
  }, [playerId])

  const chartData = useMemo(() => {
    if (!detail || detail.valuations.length === 0) return []
    const rows: { t: number; value?: number; predicted?: number }[] =
      detail.valuations.map((item) => ({
        t: new Date(`${item.date.slice(0, 10)}T00:00:00Z`).getTime(),
        value: item.market_value_eur,
      }))
    const last = rows[rows.length - 1]
    if (prediction) {
      last.predicted = last.value
      rows.push({
        t: last.t + TYPICAL_GAP_DAYS * DAY,
        predicted: prediction.predicted_value_eur,
      })
    }
    return rows
  }, [detail, prediction])

  if (error && !detail) {
    return (
      <div className="flex flex-col gap-3">
        <Link
          className="inline-flex items-center gap-1 text-sm hover:underline"
          href="/"
        >
          <ArrowLeftIcon className="size-4" /> All players
        </Link>
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      </div>
    )
  }

  const change = prediction
    ? prediction.difference_eur / Math.max(prediction.last_known_value_eur, 1)
    : null

  return (
    <div className="flex flex-col gap-4">
      <Link
        className="inline-flex w-fit items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        href="/"
      >
        <ArrowLeftIcon className="size-4" /> All players
      </Link>

      {detail ? (
        <div className="flex flex-wrap items-center gap-4">
          <PlayerAvatar
            className="size-20 text-2xl"
            name={detail.name}
            src={detail.image_url}
          />
          <div>
            <h2 className="font-display text-4xl leading-none font-semibold tracking-tight">
              {detail.name}
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {detail.sub_position ?? detail.position} · {detail.club} ·{" "}
              {leagueName(detail.league)} · {detail.age} years old
            </p>
          </div>
          <FlagBadge flag={prediction?.flag ?? detail.flag} />
        </div>
      ) : (
        <Skeleton className="h-20 w-72" />
      )}

      <div className="grid grid-cols-3 divide-x divide-sidebar-border rounded-md bg-sidebar text-sidebar-foreground">
        <StatCard
          tone="scoreboard"
          label="Latest value"
          value={detail ? euro(detail.latest_market_value_eur) : "…"}
        />
        <StatCard
          tone="scoreboard"
          emphasis
          label="Predicted next value"
          value={prediction ? euro(prediction.predicted_value_eur) : "…"}
          note={prediction ? `model: ${prediction.model_version}` : undefined}
        />
        <StatCard
          tone="scoreboard"
          label="Change"
          value={<ChangeValue onDark ratio={change} />}
          note={
            prediction
              ? `${prediction.difference_eur >= 0 ? "+" : ""}${euro(prediction.difference_eur)}`
              : undefined
          }
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Market value history and prediction</CardTitle>
          <CardDescription>
            Solid line: Transfermarkt valuations. Dashed line: the model&apos;s
            prediction for the next valuation, placed about {TYPICAL_GAP_DAYS}{" "}
            days ahead (the typical gap between valuations).
          </CardDescription>
        </CardHeader>
        <CardContent>
          {chartData.length === 0 ? (
            <Skeleton className="h-64 w-full" />
          ) : (
            <ChartContainer className="h-64 w-full" config={chartConfig}>
              <LineChart
                data={chartData}
                margin={{ left: 8, right: 16, top: 8 }}
              >
                <CartesianGrid vertical={false} />
                <XAxis
                  axisLine={false}
                  dataKey="t"
                  domain={["dataMin", "dataMax"]}
                  minTickGap={40}
                  tickFormatter={(value: number) =>
                    new Date(value).toLocaleDateString("en", {
                      month: "short",
                      year: "2-digit",
                      timeZone: "UTC",
                    })
                  }
                  tickLine={false}
                  type="number"
                />
                <YAxis
                  axisLine={false}
                  tickFormatter={euroShort}
                  tickLine={false}
                  width={56}
                />
                <ChartTooltip
                  content={
                    <ChartTooltipContent
                      formatter={(value, name) => (
                        <span className="flex w-full justify-between gap-4">
                          <span className="text-muted-foreground">
                            {chartConfig[name as keyof typeof chartConfig]
                              ?.label ?? name}
                          </span>
                          <span className="font-medium tabular-nums">
                            {euro(Number(value))}
                          </span>
                        </span>
                      )}
                      labelFormatter={(_, payload) => {
                        const t = payload?.[0]?.payload?.t
                        return typeof t === "number"
                          ? dateLabel(new Date(t).toISOString())
                          : ""
                      }}
                    />
                  }
                />
                <Line
                  dataKey="value"
                  dot={{ r: 2 }}
                  isAnimationActive={false}
                  stroke="var(--color-value)"
                  strokeWidth={2}
                  type="stepAfter"
                />
                <Line
                  connectNulls
                  dataKey="predicted"
                  dot={{ r: 3 }}
                  isAnimationActive={false}
                  stroke="var(--color-predicted)"
                  strokeDasharray="5 4"
                  strokeWidth={2}
                  type="linear"
                />
              </LineChart>
            </ChartContainer>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Profile</CardTitle>
        </CardHeader>
        <CardContent>
          {detail ? (
            <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-3 lg:grid-cols-6">
              {[
                ["Citizenship", detail.citizenship],
                ["Position", detail.sub_position ?? detail.position],
                ["Height", detail.height_cm ? `${detail.height_cm} cm` : null],
                ["Foot", detail.foot],
                [
                  "Contract until",
                  detail.contract_expires
                    ? dateLabel(detail.contract_expires)
                    : null,
                ],
                [
                  "Peak value",
                  detail.peak_value_eur ? euro(detail.peak_value_eur) : null,
                ],
              ].map(([label, value]) => (
                <div key={label}>
                  <dt className="text-xs text-muted-foreground">{label}</dt>
                  <dd className="font-medium capitalize">{value ?? "–"}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <Skeleton className="h-10 w-full" />
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Valuation history</CardTitle>
        </CardHeader>
        <CardContent className="max-h-72 overflow-y-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead className="text-right">Market value</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {detail ? (
                [...detail.valuations].reverse().map((item, index) => (
                  <TableRow key={`${item.date}-${index}`}>
                    <TableCell>{dateLabel(item.date)}</TableCell>
                    <TableCell className="text-right tabular-nums">
                      {euro(item.market_value_eur)}
                    </TableCell>
                  </TableRow>
                ))
              ) : (
                <TableRow>
                  <TableCell colSpan={2}>
                    <Skeleton className="h-5 w-full" />
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  )
}
