export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8010";

export type AuthorCandidate = {
  openalex_id: string;
  display_name: string;
  orcid?: string | null;
  institution?: string | null;
  works_count: number;
  cited_by_count: number;
  hint?: string | null;
};

export type SearchResponse = {
  query: string;
  kind: string;
  needs_name: boolean;
  scholar_user_id?: string | null;
  extracted_name?: string | null;
  extracted_orcid?: string | null;
  extracted_titles: string[];
  message?: string | null;
  candidates: AuthorCandidate[];
};

export type AuditFlag = {
  severity: "HIGH" | "MEDIUM" | "LOW";
  flag_code: string;
  evidence: string;
  affected_dois: string[];
  work_id?: string | null;
};

export type WorkAudit = {
  work_id: string;
  title: string;
  doi?: string | null;
  publication_year?: number | null;
  venue_name?: string | null;
  issn?: string | null;
  venue_tier: string;
  quartile?: string | null;
  cited_by_count: number;
  fwci?: number | null;
  is_retracted: boolean;
  landing_page_url?: string | null;
  badges: string[];
  crossref_created?: string | null;
  work_type?: string | null;
  publication_kind?: string | null;
  is_oa?: boolean | null;
  oa_status?: string | null;
  crossref_type?: string | null;
  author_count?: number | null;
  author_position?: string | null;
  is_corresponding?: boolean | null;
  citation_percentile?: number | null;
  influential_citation_count?: number | null;
  semantic_citation_count?: number | null;
  primary_topic?: string | null;
  review_priority?: number;
  review_reasons?: string[];
  contributor_roles?: string[];
  authorship_orcid?: string | null;
  crossref_orcid?: string | null;
};

export type ProfileLink = {
  label: string;
  url: string;
  source: string;
};

export type HeldOutWork = {
  work_id: string;
  title: string;
  doi?: string | null;
  publication_year?: number | null;
  venue_name?: string | null;
  cited_by_count: number;
  published_name?: string | null;
  crossref_name?: string | null;
  status: string;
  reason: string;
};

export type IdentityCheck = {
  canonical_name: string;
  cluster_works_count: number;
  cluster_cited_by_count: number;
  confirmed_works_count: number;
  held_out_count: number;
  mixed_cluster: boolean;
  summary: string;
};

export type AuditReport = {
  openalex_id: string;
  full_name: string;
  orcid?: string | null;
  affiliation?: string | null;
  h_index?: number | null;
  i10_index?: number | null;
  works_count: number;
  cited_by_count: number;
  overall_grade: string;
  quality_score: number;
  risk_score: number;
  effective_score: number;
  score_breakdown: {
    fwci_points: number;
    venue_points: number;
    influential_points: number;
    productivity_points: number;
    mean_fwci?: number | null;
    influential_ratio?: number | null;
    doi_coverage: number;
  };
  quartile_distribution: Record<string, number>;
  flags: AuditFlag[];
  works: WorkAudit[];
  framing: string;
  sources: string[];
  cached: boolean;
  report_source?: string;
  generated_at: string;
  notes: string[];
  timeline?: { year: number; works: number; citations: number }[];
  citation_metrics?: {
    citing_sample_size: number;
    self_citation_rate?: number | null;
    coauthor_citation_share?: number | null;
    citation_concentration_top3?: number | null;
    frequent_coauthor_count: number;
    independent_citation_rate?: number | null;
    early_citation_share?: number | null;
    citation_source_gap_share?: number | null;
  };
  coverage?: {
    works_analyzed: number;
    works_with_doi: number;
    crossref_checked: number;
    semantic_scholar_matched: number;
    venue_matched: number;
    confidence: number;
  };
  fingerprint?: {
    career_start?: number | null;
    career_end?: number | null;
    career_years?: number | null;
    works_analyzed: number;
    author_works_count: number;
    papers_per_year?: number | null;
    citations_per_work?: number | null;
    median_citations?: number | null;
    uncited_share?: number | null;
    recent_3y_works: number;
    first_or_sole_author_share?: number | null;
    last_author_share?: number | null;
    corresponding_share?: number | null;
    hyperauthored_share?: number | null;
    mean_author_count?: number | null;
    unique_venues: number;
    top_venue?: string | null;
    top_venue_share?: number | null;
    preprint_or_repo_share?: number | null;
    retracted_count: number;
    orcid_present: boolean;
    computed_h_index?: number | null;
    listed_h_index?: number | null;
    independent_citation_rate?: number | null;
    citation_trend?: string | null;
    work_type_counts: Record<string, number>;
    career_stage?: string | null;
    unique_coauthors?: number;
    top_coauthor_share?: number | null;
    name_alternative_count?: number;
    orcid_works_count?: number | null;
    primary_field?: string | null;
    two_year_mean_citedness?: number | null;
    middle_author_share?: number | null;
    lead_contribution_share?: number | null;
    credit_role_coverage?: number | null;
    authorship_orcid_share?: number | null;
    conference_share?: number | null;
    oa_share?: number | null;
    orcid_listed_doi_count?: number | null;
    orcid_doi_overlap?: number | null;
  } | null;
  contribution?: {
    first_or_sole_share?: number | null;
    last_author_share?: number | null;
    middle_author_share?: number | null;
    corresponding_share?: number | null;
    lead_contribution_share?: number | null;
    credit_role_coverage?: number | null;
    credit_roles: Record<string, number>;
    authorship_orcid_share?: number | null;
    crossref_orcid_share?: number | null;
    named_open_review_count: number;
  } | null;
  service?: {
    orcid_available: boolean;
    peer_review_count: number;
    peer_review_organizations: string[];
    peer_reviews: {
      organization?: string | null;
      role?: string | null;
      review_type?: string | null;
      year?: number | null;
      source?: string | null;
      review_group_id?: string | null;
    }[];
    affiliations: {
      kind: string;
      organization?: string | null;
      role?: string | null;
      department?: string | null;
      start_year?: number | null;
      end_year?: number | null;
      source?: string | null;
    }[];
    employment_count: number;
    education_count: number;
    distinction_count: number;
    service_count: number;
    membership_count: number;
    invited_position_count: number;
    funding_count: number;
    research_resource_count: number;
    named_open_reviews: string[];
    coverage_note: string;
  } | null;
  collaboration?: {
    unique_coauthors: number;
    top_coauthors: string[];
    top_coauthor_share?: number | null;
    closed_team_share?: number | null;
    international_share?: number | null;
  } | null;
  topics?: { name: string; count: number; share: number; field?: string | null }[];
  evaluation?: {
    review_level: string;
    headline: string;
    quality_reading?: string;
    risk_reading?: string;
    strengths: string[];
    concerns: string[];
    recommended_checks: string[];
    dimensions?: { key: string; label: string; score: number; status: string; detail: string }[];
    review_queue?: {
      work_id?: string | null;
      title: string;
      year?: number | null;
      severity: string;
      reason: string;
      doi?: string | null;
    }[];
    provisional?: boolean;
    career_stage_reading?: string;
    contribution_reading?: string;
    service_reading?: string;
  } | null;
  identity?: IdentityCheck | null;
  held_out_works?: HeldOutWork[];
  profile_links?: ProfileLink[];
  related_profiles?: AuthorCandidate[];
  report_version?: number;
};

async function parseError(response: Response): Promise<string> {
  try {
    const data = await response.json();
    return data.detail || JSON.stringify(data);
  } catch {
    return response.statusText;
  }
}

async function fetchWithTimeout(url: string, init: RequestInit = {}, timeoutMs = 120000): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error("The request took too long. Retry in a moment.");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export async function searchAuthors(query: string, name?: string): Promise<SearchResponse> {
  const params = new URLSearchParams({ q: query });
  if (name) params.set("name", name);
  const response = await fetchWithTimeout(`${API_URL}/api/search?${params.toString()}`, {}, 30000);
  if (!response.ok) throw new Error(await parseError(response));
  return response.json();
}

export async function resolveScreenshot(file: File, name?: string): Promise<SearchResponse> {
  const body = new FormData();
  body.append("file", file);
  if (name) body.append("name", name);
  const response = await fetchWithTimeout(
    `${API_URL}/api/resolve-screenshot`,
    {
      method: "POST",
      body,
    },
    45000,
  );
  if (!response.ok) throw new Error(await parseError(response));
  return response.json();
}

export async function fetchAudit(openalexId: string, force = false): Promise<AuditReport> {
  const suffix = force ? "?force=true" : "";
  const response = await fetchWithTimeout(
    `${API_URL}/api/audit/${encodeURIComponent(openalexId)}${suffix}`,
    { cache: "no-store" },
    180000,
  );
  if (!response.ok) throw new Error(await parseError(response));
  return response.json();
}
