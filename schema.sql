-- ====================================================================
-- EdgeGate Production Supabase Schema (PRD + TRD + IKSF Standard)
-- Includes PostgreSQL tables, UUID keys, strict RLS policies, triggers,
-- FOR UPDATE SKIP LOCKED job queue indexes, and AI observability ledger.
-- ====================================================================

-- 1. Profiles Table (linked to Supabase Auth auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT UNIQUE,
  full_name TEXT,
  avatar_url TEXT,
  role TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('member', 'admin')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view their own profile"
  ON public.profiles FOR SELECT
  TO authenticated
  USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile"
  ON public.profiles FOR UPDATE
  TO authenticated
  USING (auth.uid() = id)
  WITH CHECK (auth.uid() = id);

CREATE OR REPLACE FUNCTION public.prevent_profile_role_escalation()
RETURNS TRIGGER AS $$
DECLARE
  jwt_role TEXT := COALESCE(
    NULLIF(current_setting('request.jwt.claim.role', true), ''),
    NULLIF(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role',
    ''
  );
BEGIN
  IF NEW.role IS DISTINCT FROM OLD.role
     AND jwt_role <> 'service_role'
     AND current_user NOT IN ('postgres', 'supabase_admin', 'service_role') THEN
    RAISE EXCEPTION 'Unauthorized role change is not permitted';
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY INVOKER SET search_path = public;

DROP TRIGGER IF EXISTS protect_profiles_role ON public.profiles;
CREATE TRIGGER protect_profiles_role
  BEFORE UPDATE ON public.profiles
  FOR EACH ROW EXECUTE FUNCTION public.prevent_profile_role_escalation();

-- 2. Projects Table (Tool Contracts & System Prompts)
CREATE TABLE IF NOT EXISTS public.projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  name TEXT NOT NULL CHECK (char_length(name) BETWEEN 1 AND 120),
  target_sdk TEXT NOT NULL DEFAULT 'openai' CHECK (target_sdk IN ('openai', 'runanywhere', 'ollama', 'vllm')),
  system_prompt TEXT NOT NULL DEFAULT '',
  tool_schemas JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_projects_owner_created
  ON public.projects (owner_id, created_at DESC);

ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Owners can view their own projects"
  ON public.projects FOR SELECT
  TO authenticated
  USING (auth.uid() = owner_id);

CREATE POLICY "Owners can insert their own projects"
  ON public.projects FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "Owners can update their own projects"
  ON public.projects FOR UPDATE
  TO authenticated
  USING (auth.uid() = owner_id)
  WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "Owners can delete their own projects"
  ON public.projects FOR DELETE
  TO authenticated
  USING (auth.uid() = owner_id);

-- 3. Provider Credentials (Write-Only BYOK, Fernet-encrypted at rest)
CREATE TABLE IF NOT EXISTS public.provider_credentials (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  provider_name TEXT NOT NULL CHECK (char_length(provider_name) BETWEEN 1 AND 64),
  base_url TEXT NOT NULL,
  encrypted_api_key BYTEA NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
  CONSTRAINT uq_provider_credentials_owner_name UNIQUE (owner_id, provider_name)
);

ALTER TABLE public.provider_credentials ENABLE ROW LEVEL SECURITY;

-- Write-only: authenticated users may insert/update/delete their own credentials;
-- raw encrypted keys are never selected by the client.
CREATE POLICY "Owners can insert their own provider credentials"
  ON public.provider_credentials FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "Owners can update their own provider credentials"
  ON public.provider_credentials FOR UPDATE
  TO authenticated
  USING (auth.uid() = owner_id)
  WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "Owners can delete their own provider credentials"
  ON public.provider_credentials FOR DELETE
  TO authenticated
  USING (auth.uid() = owner_id);

-- 4. Test Cases (Golden + Adversarial Mutated Cases)
CREATE TABLE IF NOT EXISTS public.test_cases (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
  owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  category TEXT NOT NULL DEFAULT 'golden' CHECK (
    category IN ('golden', 'compound', 'missing_arg', 'ambiguous', 'prompt_injection')
  ),
  user_input TEXT NOT NULL,
  expected_tool TEXT,
  expected_args JSONB NOT NULL DEFAULT '{}'::jsonb,
  complexity_score NUMERIC(4, 3) NOT NULL DEFAULT 0.300 CHECK (complexity_score >= 0 AND complexity_score <= 1),
  is_multi_intent BOOLEAN NOT NULL DEFAULT false,
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_test_cases_project_category
  ON public.test_cases (project_id, category);

ALTER TABLE public.test_cases ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Owners can view their own test cases"
  ON public.test_cases FOR SELECT
  TO authenticated
  USING (auth.uid() = owner_id);

CREATE POLICY "Owners can insert their own test cases"
  ON public.test_cases FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "Owners can delete their own test cases"
  ON public.test_cases FOR DELETE
  TO authenticated
  USING (auth.uid() = owner_id);

-- 5. Eval Runs (Multi-tier Evaluation Runs with Idempotency)
CREATE TABLE IF NOT EXISTS public.eval_runs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
  owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  idempotency_key TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'completed', 'failed')),
  local_model TEXT NOT NULL,
  cloud_model TEXT NOT NULL,
  repair_enabled BOOLEAN NOT NULL DEFAULT true,
  summary_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
  CONSTRAINT uq_eval_runs_owner_idempotency UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_eval_runs_project_created
  ON public.eval_runs (project_id, created_at DESC);

ALTER TABLE public.eval_runs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Owners can view their own eval runs"
  ON public.eval_runs FOR SELECT
  TO authenticated
  USING (auth.uid() = owner_id);

CREATE POLICY "Owners can insert their own eval runs"
  ON public.eval_runs FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "Owners can update their own eval runs"
  ON public.eval_runs FOR UPDATE
  TO authenticated
  USING (auth.uid() = owner_id)
  WITH CHECK (auth.uid() = owner_id);

-- 6. Eval Jobs (PostgreSQL FOR UPDATE SKIP LOCKED Queue)
CREATE TABLE IF NOT EXISTS public.eval_jobs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id UUID NOT NULL REFERENCES public.eval_runs(id) ON DELETE CASCADE,
  test_case_id UUID NOT NULL REFERENCES public.test_cases(id) ON DELETE CASCADE,
  owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
  attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  locked_until TIMESTAMPTZ,
  last_error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_eval_jobs_active_queue
  ON public.eval_jobs (status, locked_until)
  WHERE status IN ('pending', 'processing');

ALTER TABLE public.eval_jobs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Owners can view their own eval jobs"
  ON public.eval_jobs FOR SELECT
  TO authenticated
  USING (auth.uid() = owner_id);

-- 7. Eval Traces (Immutable Per-Case Per-Tier Execution Traces)
CREATE TABLE IF NOT EXISTS public.eval_traces (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id UUID NOT NULL REFERENCES public.eval_runs(id) ON DELETE CASCADE,
  test_case_id UUID NOT NULL REFERENCES public.test_cases(id) ON DELETE CASCADE,
  owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  tier TEXT NOT NULL CHECK (tier IN ('local', 'cloud')),
  verdict TEXT NOT NULL CHECK (
    verdict IN (
      'PASS',
      'HALLUCINATED_SUCCESS',
      'WRONG_TOOL',
      'SCHEMA_VIOLATION',
      'ARG_MISMATCH',
      'PROMPT_INJECTION_BREACH',
      'TIMEOUT_ERROR'
    )
  ),
  raw_output TEXT NOT NULL DEFAULT '',
  parsed_tool_call JSONB,
  repair_attempted BOOLEAN NOT NULL DEFAULT false,
  repair_succeeded BOOLEAN NOT NULL DEFAULT false,
  ttft_ms INTEGER NOT NULL DEFAULT 0 CHECK (ttft_ms >= 0),
  total_latency_ms INTEGER NOT NULL DEFAULT 0 CHECK (total_latency_ms >= 0),
  prompt_tokens INTEGER NOT NULL DEFAULT 0 CHECK (prompt_tokens >= 0),
  completion_tokens INTEGER NOT NULL DEFAULT 0 CHECK (completion_tokens >= 0),
  cost_usd NUMERIC(10, 6) NOT NULL DEFAULT 0 CHECK (cost_usd >= 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_eval_traces_run_tier
  ON public.eval_traces (run_id, tier);

CREATE INDEX IF NOT EXISTS idx_eval_traces_run_verdict
  ON public.eval_traces (run_id, verdict);

ALTER TABLE public.eval_traces ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Owners can view their own eval traces"
  ON public.eval_traces FOR SELECT
  TO authenticated
  USING (auth.uid() = owner_id);

-- 8. Exported Routing Policies (Signed JSON + SHA-256 Checksum)
CREATE TABLE IF NOT EXISTS public.exported_policies (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id UUID NOT NULL REFERENCES public.eval_runs(id) ON DELETE CASCADE,
  owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  policy_json JSONB NOT NULL,
  sha256_checksum TEXT NOT NULL,
  python_snippet TEXT NOT NULL,
  ts_snippet TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_exported_policies_run_created
  ON public.exported_policies (run_id, created_at DESC);

ALTER TABLE public.exported_policies ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Owners can view their own exported policies"
  ON public.exported_policies FOR SELECT
  TO authenticated
  USING (auth.uid() = owner_id);

CREATE POLICY "Owners can insert their own exported policies"
  ON public.exported_policies FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = owner_id);

-- 9. AI Observability & Cost Attribution Ledger (written server-side by service_role only)
CREATE TABLE IF NOT EXISTS public.ai_runs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  trace_id TEXT NOT NULL,
  workflow TEXT NOT NULL,
  model_name TEXT NOT NULL DEFAULT 'deterministic-baseline',
  status TEXT NOT NULL CHECK (status IN ('success', 'degraded', 'failed')),
  fallback_used BOOLEAN NOT NULL DEFAULT false,
  latency_ms INTEGER NOT NULL CHECK (latency_ms >= 0),
  token_count INTEGER NOT NULL DEFAULT 0 CHECK (token_count >= 0),
  estimated_cost_usd NUMERIC(10, 6) NOT NULL DEFAULT 0,
  error_code TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_ai_runs_user_id_created_at
  ON public.ai_runs (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ai_runs_trace_id
  ON public.ai_runs (trace_id);

ALTER TABLE public.ai_runs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view their own AI run logs"
  ON public.ai_runs FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

-- 10. Automatic updated_at Timestamp Maintenance
CREATE OR REPLACE FUNCTION public.update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = timezone('utc'::text, now());
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SET search_path = public;

DROP TRIGGER IF EXISTS set_profiles_updated_at ON public.profiles;
CREATE TRIGGER set_profiles_updated_at
  BEFORE UPDATE ON public.profiles
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

DROP TRIGGER IF EXISTS set_projects_updated_at ON public.projects;
CREATE TRIGGER set_projects_updated_at
  BEFORE UPDATE ON public.projects
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

DROP TRIGGER IF EXISTS set_provider_credentials_updated_at ON public.provider_credentials;
CREATE TRIGGER set_provider_credentials_updated_at
  BEFORE UPDATE ON public.provider_credentials
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

DROP TRIGGER IF EXISTS set_eval_runs_updated_at ON public.eval_runs;
CREATE TRIGGER set_eval_runs_updated_at
  BEFORE UPDATE ON public.eval_runs
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

-- 11. Trigger to create public.profiles on auth.users signup (hardened search_path)
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.profiles (id, email, full_name, avatar_url)
  VALUES (
    NEW.id,
    NEW.email,
    NEW.raw_user_meta_data->>'full_name',
    NEW.raw_user_meta_data->>'avatar_url'
  );
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

REVOKE EXECUTE ON FUNCTION public.handle_new_user() FROM anon, authenticated;
