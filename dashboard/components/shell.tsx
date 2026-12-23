"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { dateLabel } from "@/lib/api";

const NAV = [
  { href: "/", label: "Rising" },
  { href: "/players", label: "All Players" },
  { href: "/compare", label: "Compare" },
  { href: "/model", label: "Model and Limits" },
];

export function Shell({
  dataAsOf,
  children,
}: {
  dataAsOf: string | null;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const active = (href: string) =>
    href === "/"
      ? pathname === "/"
      : pathname === href || pathname.startsWith(`${href}/`);
  return (
    <div className="mx-auto flex min-h-svh w-full max-w-[1440px] flex-wrap">
      <nav
        aria-label="Main"
        className="flex flex-1 basis-[220px] flex-col gap-1.5 px-5 py-7 md:max-w-[240px] md:min-w-[200px]"
      >
        <div className="display mb-4 ml-3 text-[28px] md:mb-6">Value Scout</div>
        <div className="flex flex-row flex-wrap gap-1.5 md:flex-col">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active(item.href) ? "page" : undefined}
              className={`block min-h-11 rounded-xl px-3 py-3 font-medium ${
                active(item.href)
                  ? "bg-ink font-semibold text-white"
                  : "hover:bg-tile"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </div>
        <p className="mt-auto hidden p-3 text-sm leading-snug text-muted md:block">
          {dataAsOf
            ? `Data to ${dateLabel(dataAsOf)}.`
            : "Data date unavailable."}
          <br />
          Transfermarkt values via Kaggle (CC0).
        </p>
      </nav>
      <main className="min-w-0 flex-[999_1_560px] px-5 pb-10 pt-7 md:pl-3 md:pr-8">
        {children}
      </main>
    </div>
  );
}
