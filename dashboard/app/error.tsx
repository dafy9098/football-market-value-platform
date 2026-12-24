"use client"

import { useEffect } from "react"

/** Shown inside the normal layout when a page fails, so the menu keeps working. */
export default function PageError({
  error,
}: {
  error: Error & { digest?: string }
}) {
  useEffect(() => console.error(error), [error])
  return (
    <div className="flex flex-col items-start gap-4 rounded-[20px] bg-panel px-9 py-8">
      <h1 className="display text-[32px]">This page could not load</h1>
      <p className="text-muted">
        The data service may still be starting. Try again in a few seconds.
        {error.digest ? ` Error code: ${error.digest}.` : ""}
      </p>
      <button
        type="button"
        onClick={() => {
          window.location.reload()
        }}
        className="rounded-[14px] bg-ink px-5 py-3 font-semibold text-panel"
      >
        Try Again
      </button>
    </div>
  )
}
