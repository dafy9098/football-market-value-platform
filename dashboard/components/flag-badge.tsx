import { Badge } from "@/components/ui/badge"
import type { Flag } from "@/lib/api"
import { cn } from "@/lib/utils"

export function FlagBadge({ flag }: { flag: Flag | null | undefined }) {
  if (!flag) return <span className="text-muted-foreground">–</span>
  const rising = flag === "Rising"
  return (
    <Badge
      className={cn(rising && "bg-emerald-700 text-white hover:bg-emerald-700")}
      variant={rising ? "default" : "secondary"}
    >
      {flag}
    </Badge>
  )
}
