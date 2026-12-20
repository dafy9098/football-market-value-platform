import { cn } from "@/lib/utils"

export function StatCard({
  label,
  value,
  note,
  tone = "plain",
  emphasis = false,
}: {
  label: string
  value: React.ReactNode
  note?: string
  tone?: "plain" | "scoreboard"
  emphasis?: boolean
}) {
  const board = tone === "scoreboard"
  return (
    <div className="flex min-w-0 flex-col gap-1 px-4 py-3">
      <p
        className={cn(
          "text-xs",
          board ? "text-sidebar-foreground/70" : "text-muted-foreground"
        )}
      >
        {label}
      </p>
      <p
        className={cn(
          "truncate font-display leading-none font-semibold tabular-nums",
          emphasis ? "text-5xl" : "text-3xl",
          board && emphasis && "text-[#F2B544]"
        )}
      >
        {value}
      </p>
      {note ? (
        <p
          className={cn(
            "text-xs",
            board ? "text-sidebar-foreground/70" : "text-muted-foreground"
          )}
        >
          {note}
        </p>
      ) : null}
    </div>
  )
}
