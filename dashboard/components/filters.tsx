"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useState, useTransition } from "react";
import { LEAGUE_CODES, POSITIONS, leagueName } from "@/lib/api";

const SORTS = [
  { value: "excess", label: "Growth above peers" },
  { value: "growth", label: "Predicted growth" },
  { value: "value", label: "Value now" },
  { value: "age", label: "Age" },
  { value: "name", label: "Name" },
];

const box =
  "min-h-11 rounded-xl border-[1.5px] border-hair bg-panel px-3.5 text-[15px] cursor-pointer";

export function Filters({
  basePath,
  showSortExcess = true,
}: {
  basePath: string;
  showSortExcess?: boolean;
}) {
  const router = useRouter();
  const sp = useSearchParams();
  const [pending, start] = useTransition();
  const [search, setSearch] = useState(sp.get("search") ?? "");

  function update(next: Record<string, string>) {
    const p = new URLSearchParams(sp.toString());
    for (const [k, v] of Object.entries(next)) {
      if (v) p.set(k, v);
      else p.delete(k);
    }
    p.delete("page");
    start(() =>
      router.replace(`${basePath}?${p.toString()}`, { scroll: false }),
    );
  }

  const sorts = showSortExcess
    ? SORTS
    : SORTS.filter((s) => s.value !== "excess");

  return (
    <form
      role="search"
      aria-busy={pending}
      className="flex flex-wrap items-center gap-2.5"
      onSubmit={(e) => {
        e.preventDefault();
        update({ search });
      }}
    >
      <label className="sr-only" htmlFor="f-pos">
        Position
      </label>
      <select
        id="f-pos"
        className={box}
        value={sp.get("position") ?? ""}
        onChange={(e) => update({ position: e.target.value })}
      >
        <option value="">Position: All</option>
        {POSITIONS.map((p) => (
          <option key={p}>{p}</option>
        ))}
      </select>
      <label className="sr-only" htmlFor="f-league">
        League
      </label>
      <select
        id="f-league"
        className={box}
        value={sp.get("league") ?? ""}
        onChange={(e) => update({ league: e.target.value })}
      >
        <option value="">League: All</option>
        {LEAGUE_CODES.map((c) => (
          <option key={c} value={c}>
            {leagueName(c)}
          </option>
        ))}
      </select>
      <label className="sr-only" htmlFor="f-amin">
        Minimum age
      </label>
      <input
        id="f-amin"
        type="number"
        min={14}
        max={50}
        placeholder="Age from"
        defaultValue={sp.get("age_min") ?? ""}
        className={`${box} w-28`}
        onBlur={(e) =>
          e.target.value !== (sp.get("age_min") ?? "") &&
          update({ age_min: e.target.value })
        }
      />
      <label className="sr-only" htmlFor="f-amax">
        Maximum age
      </label>
      <input
        id="f-amax"
        type="number"
        min={14}
        max={50}
        placeholder="Age to"
        defaultValue={sp.get("age_max") ?? ""}
        className={`${box} w-28`}
        onBlur={(e) =>
          e.target.value !== (sp.get("age_max") ?? "") &&
          update({ age_max: e.target.value })
        }
      />
      <label className="sr-only" htmlFor="f-sort">
        Sort
      </label>
      <select
        id="f-sort"
        className={box}
        value={sp.get("sort") ?? sorts[0].value}
        onChange={(e) => update({ sort: e.target.value })}
      >
        {sorts.map((s) => (
          <option key={s.value} value={s.value}>
            Sort: {s.label}
          </option>
        ))}
      </select>
      <label className="sr-only" htmlFor="f-search">
        Search a player
      </label>
      <input
        id="f-search"
        type="search"
        placeholder="Search a player"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className={`${box} ml-auto min-w-[200px] cursor-text`}
      />
    </form>
  );
}
