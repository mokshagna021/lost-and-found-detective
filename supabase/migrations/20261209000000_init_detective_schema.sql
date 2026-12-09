-- The Lost & Found Detective — Supabase PostgreSQL Schema
-- Aligned with Supabase Postgres Best Practices & Security Rules

CREATE TABLE IF NOT EXISTS public.users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('student', 'finder', 'admin')),
    account_status TEXT NOT NULL DEFAULT 'active' CHECK (account_status IN ('active', 'suspended')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.lost_items (
    lost_item_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    item_name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    brand TEXT NOT NULL DEFAULT 'Unknown',
    colour TEXT NOT NULL,
    distinguishing_features TEXT NOT NULL,
    image_urls JSONB NOT NULL DEFAULT '[]'::jsonb,
    lost_date TEXT NOT NULL,
    lost_time TEXT NOT NULL,
    location TEXT NOT NULL,
    additional_info TEXT NOT NULL DEFAULT '',
    contact_preference TEXT NOT NULL DEFAULT 'In-App Platform Messaging',
    confidential_clues TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'REPORTED',
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.found_items (
    found_item_id TEXT PRIMARY KEY,
    finder_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    item_name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    colour TEXT NOT NULL,
    brand TEXT NOT NULL DEFAULT 'Not Visible',
    distinguishing_features TEXT NOT NULL,
    image_urls JSONB NOT NULL DEFAULT '[]'::jsonb,
    found_date TEXT NOT NULL,
    found_time TEXT NOT NULL,
    location TEXT NOT NULL,
    safe_handover_location TEXT NOT NULL DEFAULT 'Campus Security Desk',
    additional_notes TEXT NOT NULL DEFAULT '',
    confidential_details TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'REPORTED',
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.matches (
    match_id TEXT PRIMARY KEY,
    lost_item_id TEXT NOT NULL REFERENCES public.lost_items(lost_item_id) ON DELETE CASCADE,
    found_item_id TEXT NOT NULL REFERENCES public.found_items(found_item_id) ON DELETE CASCADE,
    visual_similarity DOUBLE PRECISION NOT NULL DEFAULT 0,
    description_similarity DOUBLE PRECISION NOT NULL DEFAULT 0,
    distinguishing_feature_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    location_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    time_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    category_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    overall_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    confidence_band TEXT NOT NULL,
    reasoning JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_mode TEXT NOT NULL DEFAULT 'demo_heuristic',
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.verifications (
    verification_id TEXT PRIMARY KEY,
    match_id TEXT NOT NULL REFERENCES public.matches(match_id) ON DELETE CASCADE,
    lost_item_id TEXT NOT NULL REFERENCES public.lost_items(lost_item_id) ON DELETE CASCADE,
    found_item_id TEXT NOT NULL REFERENCES public.found_items(found_item_id) ON DELETE CASCADE,
    claimant_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    questions JSONB NOT NULL DEFAULT '[]'::jsonb,
    encrypted_or_protected_answers TEXT NOT NULL DEFAULT '',
    claimant_responses JSONB NOT NULL DEFAULT '[]'::jsonb,
    verification_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    verification_status TEXT NOT NULL DEFAULT 'Verification Pending',
    high_risk BOOLEAN NOT NULL DEFAULT FALSE,
    flagged_reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    reviewed_by TEXT REFERENCES public.users(user_id) ON DELETE SET NULL,
    reviewer_notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.notifications (
    notification_id TEXT PRIMARY KEY,
    recipient_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    notification_type TEXT NOT NULL,
    message TEXT NOT NULL,
    related_report_id TEXT NOT NULL,
    dedupe_key TEXT NOT NULL DEFAULT '',
    read_status BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.recoveries (
    recovery_id TEXT PRIMARY KEY,
    match_id TEXT NOT NULL REFERENCES public.matches(match_id) ON DELETE CASCADE,
    lost_item_id TEXT NOT NULL REFERENCES public.lost_items(lost_item_id) ON DELETE CASCADE,
    found_item_id TEXT NOT NULL REFERENCES public.found_items(found_item_id) ON DELETE CASCADE,
    handover_location TEXT NOT NULL,
    proposed_time TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    owner_confirmation BOOLEAN NOT NULL DEFAULT FALSE,
    finder_confirmation BOOLEAN NOT NULL DEFAULT FALSE,
    admin_approved BOOLEAN NOT NULL DEFAULT FALSE,
    recovery_status TEXT NOT NULL DEFAULT 'HANDOVER SCHEDULED',
    dispute_reason TEXT NOT NULL DEFAULT '',
    resolution_notes TEXT NOT NULL DEFAULT '',
    resolved_by TEXT REFERENCES public.users(user_id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS public.agent_logs (
    log_id TEXT PRIMARY KEY,
    agent_name TEXT NOT NULL,
    report_id TEXT NOT NULL,
    action TEXT NOT NULL,
    result JSONB NOT NULL DEFAULT '{}'::jsonb,
    execution_status TEXT NOT NULL DEFAULT 'completed',
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.investigations (
    report_id TEXT PRIMARY KEY,
    report_type TEXT NOT NULL CHECK (report_type IN ('lost', 'found')),
    vision_analysis JSONB NOT NULL DEFAULT '{}'::jsonb,
    description_analysis JSONB NOT NULL DEFAULT '{}'::jsonb,
    duplicate_candidates JSONB NOT NULL DEFAULT '[]'::jsonb,
    timeline JSONB NOT NULL DEFAULT '[]'::jsonb,
    match_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_mode TEXT NOT NULL DEFAULT 'demo_heuristic',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.flagged_content (
    flag_id TEXT PRIMARY KEY,
    report_type TEXT NOT NULL CHECK (report_type IN ('lost', 'found', 'match')),
    report_id TEXT NOT NULL,
    reported_by TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    reviewed_by TEXT REFERENCES public.users(user_id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.password_resets (
    email TEXT PRIMARY KEY,
    token TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes on foreign keys and query filter paths
CREATE INDEX IF NOT EXISTS idx_lost_items_user ON public.lost_items(user_id);
CREATE INDEX IF NOT EXISTS idx_lost_items_cat_status ON public.lost_items(category, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_found_items_finder ON public.found_items(finder_id);
CREATE INDEX IF NOT EXISTS idx_found_items_cat_status ON public.found_items(category, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_matches_lost_score ON public.matches(lost_item_id, overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_matches_found ON public.matches(found_item_id);
CREATE INDEX IF NOT EXISTS idx_verifications_match ON public.verifications(match_id);
CREATE INDEX IF NOT EXISTS idx_verifications_claimant ON public.verifications(claimant_id);
CREATE INDEX IF NOT EXISTS idx_verifications_lost_found ON public.verifications(lost_item_id, found_item_id);
CREATE INDEX IF NOT EXISTS idx_verifications_reviewer ON public.verifications(reviewed_by);
CREATE INDEX IF NOT EXISTS idx_notifications_recipient ON public.notifications(recipient_id, read_status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_recoveries_match ON public.recoveries(match_id);
CREATE INDEX IF NOT EXISTS idx_recoveries_lost_found ON public.recoveries(lost_item_id, found_item_id);
CREATE INDEX IF NOT EXISTS idx_recoveries_resolver ON public.recoveries(resolved_by);
CREATE INDEX IF NOT EXISTS idx_agent_logs_report ON public.agent_logs(report_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_flagged_reporter ON public.flagged_content(reported_by);
CREATE INDEX IF NOT EXISTS idx_flagged_reviewer ON public.flagged_content(reviewed_by);

-- Enforce Row Level Security on every exposed public table
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lost_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.found_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.matches ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.verifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recoveries ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.investigations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.flagged_content ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.password_resets ENABLE ROW LEVEL SECURITY;

-- Deny direct anonymous/authenticated REST reads/writes to protect PII, password hashes, and confidential verification answers.
-- FastAPI backend mediates all requests using the privileged service_role key (which bypasses RLS) and enforces RBAC + redaction.
REVOKE ALL ON TABLE public.users, public.lost_items, public.found_items, public.matches, public.verifications,
    public.notifications, public.recoveries, public.agent_logs, public.investigations, public.flagged_content,
    public.password_resets FROM anon, authenticated;
