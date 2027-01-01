import Link from "next/link";

const NAV = [
  { href: "/", label: "Search" },
  { href: "/privacy", label: "Privacy" },
  { href: "/terms", label: "Terms" },
];

export default function SiteHeader() {
  return (
    <header className="sticky top-0 z-20 border-b border-ink/10 bg-paper/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <Link href="/" className="flex items-center gap-3">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink text-sm font-semibold text-paper">
            SA
          </span>
          <span>
            <span className="block font-serif text-lg leading-none">ScholarAudit</span>
            <span className="text-[11px] uppercase tracking-[0.18em] text-ink/50">Public metadata review</span>
          </span>
        </Link>
        <nav className="flex items-center gap-4 text-sm text-ink/70">
          {NAV.map((item) => (
            <Link key={item.href} href={item.href} className="hover:text-ink">
              {item.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
