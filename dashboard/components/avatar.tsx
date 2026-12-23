"use client";

import { useEffect, useRef, useState } from "react";

export function Avatar({
  name,
  src,
  size = 44,
}: {
  name: string;
  src: string | null;
  size?: number;
}) {
  const [broken, setBroken] = useState(false);
  const img = useRef<HTMLImageElement>(null);
  // an image can fail before React attaches onError, so check once on mount
  useEffect(() => {
    const el = img.current;
    if (el && el.complete && el.naturalWidth === 0) setBroken(true);
  }, [src]);
  const initials = name
    .split(" ")
    .filter(Boolean)
    .map((w) => w[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
  const style = { width: size, height: size, fontSize: Math.round(size / 3.2) };
  if (!src || broken)
    return (
      <span
        aria-hidden="true"
        style={style}
        className="flex flex-none items-center justify-center rounded-full bg-tile font-semibold"
      >
        {initials}
      </span>
    );
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      ref={img}
      src={src}
      alt=""
      width={size}
      height={size}
      style={{ width: size, height: size }}
      className="flex-none rounded-full bg-tile object-cover"
      onError={() => setBroken(true)}
    />
  );
}
