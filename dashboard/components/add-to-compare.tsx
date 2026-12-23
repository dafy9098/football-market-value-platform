"use client";

import { useRouter } from "next/navigation";

const KEY = "value-scout-compare";

export function AddToCompare({ id }: { id: number }) {
  const router = useRouter();
  return (
    <button
      type="button"
      className="min-h-11 cursor-pointer rounded-xl bg-ink px-5 py-3 font-semibold text-white"
      onClick={() => {
        let ids: number[] = [];
        try {
          ids = JSON.parse(localStorage.getItem(KEY) ?? "[]");
        } catch {
          ids = [];
        }
        ids = [...ids.filter((x) => x !== id), id].slice(-3);
        try {
          localStorage.setItem(KEY, JSON.stringify(ids));
        } catch {
          /* ignore */
        }
        router.push(`/compare?ids=${ids.join(",")}`);
      }}
    >
      Add To Compare
    </button>
  );
}
