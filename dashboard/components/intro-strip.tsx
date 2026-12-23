"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";
import { dateLabel } from "@/lib/api";

const KEY = "value-scout-intro-dismissed";
const EVENT = "value-scout-intro";

function subscribe(onChange: () => void) {
  window.addEventListener(EVENT, onChange);
  return () => window.removeEventListener(EVENT, onChange);
}

function isDismissed(): boolean {
  try {
    return localStorage.getItem(KEY) === "1";
  } catch {
    return false; // storage unavailable: keep the strip
  }
}

export function IntroStrip({ dataAsOf }: { dataAsOf: string | null }) {
  const dismissed = useSyncExternalStore(subscribe, isDismissed, () => false);
  if (dismissed) return null;
  return (
    <section
      aria-label="About this tool"
      className="flex flex-wrap items-center gap-3 rounded-[14px] bg-tile py-3 pl-[18px] pr-2"
    >
      <p className="min-w-[260px] flex-1 text-[15px] leading-normal">
        Estimates which players will gain value faster than their peers, from
        Transfermarkt valuations
        {dataAsOf ? ` to ${dateLabel(dataAsOf)}` : ""}.
      </p>
      <Link
        href="/model"
        className="min-h-11 rounded-xl bg-ink px-[18px] py-3 text-[15px] font-semibold text-white"
      >
        How It Works
      </Link>
      <button
        type="button"
        aria-label="Dismiss"
        className="size-11 cursor-pointer text-xl"
        onClick={() => {
          try {
            localStorage.setItem(KEY, "1");
          } catch {
            /* ignore */
          }
          window.dispatchEvent(new Event(EVENT));
        }}
      >
        ×
      </button>
    </section>
  );
}
