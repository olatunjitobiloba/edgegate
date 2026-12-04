# Chunk 1: Database Schema & RLS (`schema.sql`)
- [x] `profiles` with immutable role trigger & `auth.users` signup trigger
- [ ] `projects` (JSONB `tool_schemas`, `system_prompt`, `target_sdk`, RLS `auth.uid() = owner_id`)
- [ ] `provider_credentials` (Fernet-encrypted BYTEA `encrypted_api_key`, unique `(owner_id, provider_name)`)
- [ ] `test_cases` (`category`, `user_input`, `expected_tool`, `expected_args`, `complexity_score`, `is_multi_intent`)
- [ ] `eval_runs` (`idempotency_key`, `status`, `local_model`, `cloud_model`, `summary_metrics`)
- [ ] `eval_jobs` (partial index `(status, locked_until) WHERE status IN ('pending', 'processing')`)
- [ ] `eval_traces` (`tier`, `verdict`, `raw_output`, `parsed_tool_call`, `ttft_ms`, `total_latency_ms`, `cost_usd`)
- [ ] `exported_policies` & `ai_runs` observability ledger
