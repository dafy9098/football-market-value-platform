"use client"

import { useState } from "react"
import { cn } from "@/lib/utils"

function initials(name: string): string {
  const parts = name.split(/\s+/).filter(Boolean)
  return (
    (parts[0]?.[0] ?? "") + (parts.length > 1 ? (parts.at(-1)?.[0] ?? "") : "")
  ).toUpperCase()
}

/**
 * Shows the Transfermarkt portrait by linking to its URL (nothing is copied or stored),
 * and falls back to the player's initials if the image is missing or blocked.
 */
export function PlayerAvatar({
  name,
  src,
  className,
}: {
  name: string
  src: string | null
  className?: string
}) {
  const [failed, setFailed] = useState(false)
  const box = cn(
    "flex shrink-0 items-center justify-center overflow-hidden rounded-full bg-muted font-display font-semibold text-muted-foreground",
    className
  )
  if (!src || failed)
    return (
      <span aria-hidden className={box}>
        {initials(name)}
      </span>
    )
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      alt=""
      className={cn(box, "object-cover object-top")}
      loading="lazy"
      onError={() => setFailed(true)}
      referrerPolicy="no-referrer"
      src={src}
    />
  )
}
