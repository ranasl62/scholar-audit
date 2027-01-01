CREATE TABLE IF NOT EXISTS journals (
    issn VARCHAR(16) PRIMARY KEY,
    issn_secondary VARCHAR(16),
    title TEXT NOT NULL,
    sjr_score NUMERIC(8,3),
    quartile VARCHAR(4),
    h_index INTEGER,
    in_scimago BOOLEAN DEFAULT FALSE,
    in_doaj BOOLEAN DEFAULT FALSE,
    coverage_end_year INTEGER,
    official_domain TEXT
);

CREATE INDEX IF NOT EXISTS idx_journals_issn_sec ON journals(issn_secondary);

CREATE TABLE IF NOT EXISTS scholar_audits (
    openalex_id VARCHAR(32) PRIMARY KEY,
    full_name TEXT NOT NULL,
    orcid VARCHAR(32),
    affiliation TEXT,
    overall_grade VARCHAR(2),
    quality_score INTEGER,
    risk_score INTEGER,
    report_payload JSONB NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_flags (
    id SERIAL PRIMARY KEY,
    openalex_id VARCHAR(32) REFERENCES scholar_audits(openalex_id) ON DELETE CASCADE,
    severity VARCHAR(10),
    flag_code VARCHAR(64),
    evidence TEXT NOT NULL,
    affected_dois TEXT[]
);

CREATE INDEX IF NOT EXISTS idx_audit_flags_openalex ON audit_flags(openalex_id);
