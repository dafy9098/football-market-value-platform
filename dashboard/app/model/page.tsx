"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts"
import { ChangeValue } from "@/components/change-value"
import { FlagBadge } from "@/components/flag-badge"
import { StatCard } from "@/components/stat-card"
import { Badge } from "@/components/ui/badge"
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
import {
  API_URL,
  type Metrics,
  type Prediction,
  euro,
  request,
} from "@/lib/api"

const chartConfig = {
  mae: { label: "MAE (log scale)", color: "var(--chart-2)" },
} satisfies ChartConfig

export default function ModelPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [recent, setRecent] = useState<Prediction[]>([])
  const [error, setError] = useState("")

  useEffect(() => {
    request<Metrics>("/metrics")
      .then(setMetrics)
      .catch((cause: unknown) =>
        setError(
          cause instanceof Error
            ? cause.message
            : "Could not load model metrics."
        )
      )
  }, [])

  useEffect(() => {
    const source = new EventSource(`${API_URL}/stream/predictions`)
    source.onmessage = (event) => {
      try {
        setRecent(JSON.parse(event.data) as Prediction[])
      } catch {
        /* ignore malformed event */
      }
    }
    return () => source.close()
  }, [])

  const seasons = metrics
    ? Object.entries(metrics.error_by_season).map(([season, mae]) => ({
        season,
        mae,
      }))
    : []
  const baseline = metrics?.persistence_baseline

  return (
    <div className="flex flex-col gap-4">
      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      <div className="grid grid-cols-2 divide-x border-y lg:grid-cols-4">
        <StatCard
          label="Model"
          value={metrics?.model_name ?? "…"}
          note="predicts the next valuation"
        />
        <StatCard
          label="MAE (log scale)"
          value={metrics ? metrics.mae_log.toFixed(4) : "…"}
          note={
            baseline
              ? `no-change baseline: ${baseline.mae_log.toFixed(4)}`
              : "lower is better"
          }
        />
        <StatCard
          label="R²"
          value={metrics ? metrics.r2.toFixed(4) : "…"}
          note={
            baseline
              ? `no-change baseline: ${baseline.r2.toFixed(4)}`
              : "higher is better"
          }
        />
        <StatCard
          label="Beats the no-change baseline?"
          value={
            metrics?.beats_persistence == null
              ? "…"
              : metrics.beats_persistence
                ? "Yes, narrowly"
                : "No"
          }
          note="single time-based holdout"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Error per season</CardTitle>
          <CardDescription>
            Mean absolute error on the log scale for each test season. Watching
            it over time shows whether the model drifts.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ChartContainer className="h-60 w-full" config={chartConfig}>
            <BarChart data={seasons} margin={{ left: 8, right: 8, top: 8 }}>
              <CartesianGrid vertical={false} />
              <XAxis axisLine={false} dataKey="season" tickLine={false} />
              <YAxis
                axisLine={false}
                domain={[0, "auto"]}
                tickLine={false}
                width={40}
              />
              <ChartTooltip content={<ChartTooltipContent />} />
              <Bar
                dataKey="mae"
                fill="var(--color-mae)"
                isAnimationActive={false}
                radius={4}
              />
            </BarChart>
          </ChartContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            Recent predictions{" "}
            <Badge className="font-sans" variant="outline">
              updates every 2 s
            </Badge>
          </CardTitle>
          <CardDescription>
            Predictions the API has served recently, pushed to this page over
            Server-Sent Events. This is not the streaming replay pipeline; that
            part is still planned. Open a player to generate one.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {recent.length === 0 ? (
            <p className="text-sm text-muted-foreground">No predictions yet.</p>
          ) : (
            <ul className="divide-y">
              {recent.map((item) => (
                <li
                  className="flex items-center justify-between gap-3 py-2 text-sm"
                  key={`${item.player_id}-${item.predicted_at}`}
                >
                  <Link
                    className="font-medium hover:underline"
                    href={`/players/${item.player_id}`}
                  >
                    {item.player_name}
                  </Link>
                  <span className="ml-auto flex items-center gap-3 tabular-nums">
                    <span className="text-muted-foreground">
                      {euro(item.last_known_value_eur)} →{" "}
                      {euro(item.predicted_value_eur)}
                    </span>
                    <ChangeValue
                      className="w-16"
                      ratio={
                        item.difference_eur /
                        Math.max(item.last_known_value_eur, 1)
                      }
                    />
                  </span>
                  <FlagBadge flag={item.flag} />
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
