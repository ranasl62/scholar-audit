const KEY = "scholaraudit-recent";

export type RecentAudit = {
  openalex_id: string;
  display_name: string;
  institution?: string | null;
};

export function readRecentAudits(): RecentAudit[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(KEY);
    const parsed = raw ? (JSON.parse(raw) as RecentAudit[]) : [];
    return Array.isArray(parsed) ? parsed.slice(0, 6) : [];
  } catch {
    return [];
  }
}

export function rememberAudit(item: RecentAudit) {
  if (typeof window === "undefined") return;
  const next = [item, ...readRecentAudits().filter((row) => row.openalex_id !== item.openalex_id)].slice(0, 6);
  window.localStorage.setItem(KEY, JSON.stringify(next));
}
