import { ArrowDownIcon, ArrowUpIcon, MinusIcon } from "lucide-react"
import { cn } from "@/lib/utils"

/** Percentage change with colour and an arrow (green up, red down) so it also reads without colour. */
export function ChangeValue({
  ratio,
  className,
  onDark = false,
}: {
  ratio: number | null
  className?: string
  onDark?: boolean
}) {
  if (ratio === null) return <span className="text-muted-foreground">…</span>
  const rounded = Math.round(ratio * 1000) / 10
  const tone =
    rounded > 0
      ? onDark
        ? "text-emerald-400"
        : "text-emerald-700"
      : rounded < 0
        ? onDark
          ? "text-red-400"
          : "text-red-700"
        : "text-muted-foreground"
  const Icon =
    rounded > 0 ? ArrowUpIcon : rounded < 0 ? ArrowDownIcon : MinusIcon
  return (
    <span
      className={cn(
        "inline-flex items-center justify-end gap-0.5 tabular-nums",
        tone,
        className
      )}
    >
      <Icon className="size-[0.7em]" />
      {`${rounded > 0 ? "+" : ""}${rounded.toFixed(1)}%`}
    </span>
  )
}
