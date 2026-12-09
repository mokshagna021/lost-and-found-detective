-- Add covering indexes for found_item_id foreign keys and explicit service_role policies
CREATE INDEX IF NOT EXISTS idx_verifications_found ON public.verifications(found_item_id);
CREATE INDEX IF NOT EXISTS idx_recoveries_found ON public.recoveries(found_item_id);

-- Explicit server-only access policies (anon & authenticated remain completely denied)
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'users', 'lost_items', 'found_items', 'matches', 'verifications',
        'notifications', 'recoveries', 'agent_logs', 'investigations',
        'flagged_content', 'password_resets'
    ] LOOP
        EXECUTE format(
            'CREATE POLICY "service_role_access" ON public.%I FOR ALL TO service_role USING (true) WITH CHECK (true);',
            tbl
        );
    END LOOP;
END $$;
