-- ScholarScout AI — Supabase Free PostgreSQL Row Level Security (RLS) Setup
-- Run this in Supabase SQL Editor AFTER running Alembic migration 0001_initial_schema.
-- Service-role key (backend only) bypasses RLS. Public/anon/authenticated access is strictly scoped.

-- 1. Enable RLS on every application table
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE scholarship_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE scholarships ENABLE ROW LEVEL SECURITY;
ALTER TABLE eligibility_requirements ENABLE ROW LEVEL SECURITY;
ALTER TABLE application_deadlines ENABLE ROW LEVEL SECURITY;
ALTER TABLE verification_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE saved_scholarships ENABLE ROW LEVEL SECURITY;
ALTER TABLE application_tracking ENABLE ROW LEVEL SECURITY;
ALTER TABLE scholarship_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_run_logs ENABLE ROW LEVEL SECURITY;

-- 2. User profiles: strictly isolated to the owning user
DROP POLICY IF EXISTS "users_read_own_profile" ON user_profiles;
CREATE POLICY "users_read_own_profile"
  ON user_profiles FOR SELECT
  TO authenticated
  USING (auth.uid() = id);

DROP POLICY IF EXISTS "users_update_own_profile" ON user_profiles;
CREATE POLICY "users_update_own_profile"
  ON user_profiles FOR UPDATE
  TO authenticated
  USING (auth.uid() = id)
  WITH CHECK (
    auth.uid() = id
    -- Prevent self-escalation to admin role through PostgREST
    AND role = (SELECT role FROM user_profiles WHERE id = auth.uid())
  );

-- 3. Saved scholarships: user-owned only
DROP POLICY IF EXISTS "users_manage_own_saved" ON saved_scholarships;
CREATE POLICY "users_manage_own_saved"
  ON saved_scholarships FOR ALL
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

-- 4. Application tracking: user-owned only
DROP POLICY IF EXISTS "users_manage_own_applications" ON application_tracking;
CREATE POLICY "users_manage_own_applications"
  ON application_tracking FOR ALL
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

-- 5. Public read-only scholarship catalog tables (writes restricted to backend service role)
DROP POLICY IF EXISTS "public_read_scholarships" ON scholarships;
CREATE POLICY "public_read_scholarships"
  ON scholarships FOR SELECT
  TO anon, authenticated
  USING (is_active = TRUE);

DROP POLICY IF EXISTS "public_read_sources" ON scholarship_sources;
CREATE POLICY "public_read_sources"
  ON scholarship_sources FOR SELECT
  TO anon, authenticated
  USING (is_active = TRUE);

DROP POLICY IF EXISTS "public_read_requirements" ON eligibility_requirements;
CREATE POLICY "public_read_requirements"
  ON eligibility_requirements FOR SELECT
  TO anon, authenticated
  USING (TRUE);

DROP POLICY IF EXISTS "public_read_deadlines" ON application_deadlines;
CREATE POLICY "public_read_deadlines"
  ON application_deadlines FOR SELECT
  TO anon, authenticated
  USING (TRUE);

DROP POLICY IF EXISTS "public_read_verification_history" ON verification_history;
CREATE POLICY "public_read_verification_history"
  ON verification_history FOR SELECT
  TO anon, authenticated
  USING (TRUE);

DROP POLICY IF EXISTS "public_read_embeddings" ON scholarship_embeddings;
CREATE POLICY "public_read_embeddings"
  ON scholarship_embeddings FOR SELECT
  TO anon, authenticated
  USING (TRUE);

-- 6. job_run_logs: NO anon/authenticated policy (backend service role / admin only)

-- 7. Auto-create user_profiles row on Supabase Auth signup (always defaults role to 'user')
CREATE OR REPLACE FUNCTION public.handle_new_auth_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
  INSERT INTO public.user_profiles (
    id, email, full_name, role, preferred_countries, created_at, updated_at
  )
  VALUES (
    NEW.id,
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'full_name', NULL),
    'user',
    '[]'::json,
    NOW(),
    NOW()
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_auth_user();
