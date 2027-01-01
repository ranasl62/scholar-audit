"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import HeaderSearch from "@/components/HeaderSearch";

const NAV = [
  { href: "/", label: "Search" },
  { href: "/privacy", label: "Privacy" },
  { href: "/terms", label: "Terms" },
];

export default function SiteHeader() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-white/95 backdrop-blur">
      <div className="mx-auto max-w-6xl px-4 py-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link href="/" className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy text-sm font-semibold tracking-wide text-white">
              SA
            </span>
            <span>
              <span className="block font-serif text-xl leading-none text-ink">ScholarAudit</span>
              <span className="mt-1 hidden text-xs font-medium uppercase tracking-[0.16em] text-muted sm:block">
                Public metadata review
              </span>
            </span>
          </Link>
          <div className="hidden min-w-[16rem] flex-1 md:block lg:max-w-md">
            <HeaderSearch />
          </div>
          <nav className="flex items-center gap-1 text-sm font-medium">
            {NAV.map((item) => {
              const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-lg px-3 py-2 transition ${
                    active ? "bg-navy text-white" : "text-muted hover:bg-paper hover:text-ink"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <div className="mt-3 md:hidden">
          <HeaderSearch compact />
        </div>
      </div>
    </header>
  );
}
