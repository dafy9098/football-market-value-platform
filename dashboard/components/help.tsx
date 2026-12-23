"use client";

import { useEffect, useId, useRef, useState } from "react";

/** The "?" button: hover, click or keyboard opens a short explanation. */
export function Help({
  label,
  title,
  children,
  accent = false,
  align = "left",
}: {
  label: string;
  title: string;
  children: React.ReactNode;
  accent?: boolean;
  align?: "left" | "right";
}) {
  const [open, setOpen] = useState(false);
  const [pinned, setPinned] = useState(false);
  const id = useId();
  const box = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        setPinned(false);
      }
    };
    const onDown = (e: MouseEvent) => {
      if (box.current && !box.current.contains(e.target as Node)) {
        setOpen(false);
        setPinned(false);
      }
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
    };
  }, [open]);

  return (
    <span
      ref={box}
      className="relative inline-flex"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => !pinned && setOpen(false)}
    >
      <button
        type="button"
        aria-label={label}
        aria-expanded={open}
        aria-controls={id}
        onClick={() => {
          setPinned(!pinned);
          setOpen(!pinned);
        }}
        className="flex size-11 cursor-pointer items-center justify-center"
      >
        <span
          className={`flex size-[22px] items-center justify-center rounded-full border-2 border-ink text-[13px] font-semibold ${
            accent ? "bg-rise" : "bg-transparent"
          }`}
        >
          ?
        </span>
      </button>
      {open && (
        <div
          id={id}
          role="dialog"
          aria-label={title}
          className={`absolute top-11 z-20 flex w-[min(340px,80vw)] flex-col gap-2 rounded-2xl border-2 border-ink bg-panel p-5 shadow-[6px_6px_0_var(--ink)] ${
            align === "right" ? "right-0" : "left-0"
          }`}
        >
          <div className="text-lg font-semibold">{title}</div>
          <div className="text-[15px] leading-normal text-[#2b2b29]">
            {children}
          </div>
        </div>
      )}
    </span>
  );
}
