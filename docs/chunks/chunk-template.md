# Chunk [NUMBER]: [CHUNK_TITLE]
> **IKSF Chunk Planning Gate**: Complete all 30 questions before implementing any feature code.

## 1. Product Goal & Scope (Questions 1–5)
1. **What is the exact user problem this chunk solves?**
   - *Answer:*
2. **What are the concrete deliverables required for completion?**
   - *Answer:*
3. **What is explicitly OUT OF SCOPE for this chunk?**
   - *Answer:*
4. **Who are the primary actors/roles interacting with this chunk?**
   - *Answer:*
5. **What is the definition of success for this chunk in one sentence?**
   - *Answer:*

## 2. Roles, Permissions & Auth Boundaries (Questions 6–10)
6. **Which routes or API endpoints in this chunk require authentication?**
   - *Answer:*
7. **What happens when an unauthenticated user attempts access?**
   - *Answer:*
8. **What role-based access controls (RBAC) apply to these actions?**
   - *Answer:*
9. **How does Supabase Row-Level Security (RLS) enforce tenant isolation?**
   - *Answer:*
10. **Are there any shared test credentials required to inspect this flow?**
   - *Answer:*

## 3. Data Model & Persistence (Questions 11–15)
11. **Which Supabase tables are created, read, updated, or deleted?**
   - *Answer:*
12. **What are the primary keys, foreign keys, and unique constraints?**
   - *Answer:*
13. **Are any fields nullable, and how are default values handled?**
   - *Answer:*
14. **Is any hardcoded mock data eliminated in favor of real database persistence?**
   - *Answer:*
15. **Does this chunk require database migration scripts in `schema.sql`?**
   - *Answer:*

## 4. UX States & Component Architecture (Questions 16–20)
16. **What does the Loading State look like (e.g. skeleton loaders)?**
   - *Answer:*
17. **What does the Empty State look like (illustration + CTA)?**
   - *Answer:*
18. **What does the Error State display (user-friendly message, no raw traces)?**
   - *Answer:*
19. **What does the Success State display (toast, confirmation modal)?**
   - *Answer:*
20. **How does this view render on a 375px mobile viewport?**
   - *Answer:*

## 5. API Contracts & Validation (Questions 21–25)
21. **What are the exact Zod schemas for incoming frontend payloads?**
   - *Answer:*
22. **What are the Pydantic schemas for the Python backend endpoints?**
   - *Answer:*
23. **How does TanStack Query handle query caching and cache invalidation?**
   - *Answer:*
24. **Are optimistic updates used for immediate user feedback?**
   - *Answer:*
25. **How are HTTP 4xx, 429, and 5xx errors propagated and handled?**
   - *Answer:*

## 6. Verification, Evidence & Edge Cases (Questions 26–30)
26. **What edge cases (e.g. empty strings, zero values, network loss) could break this?**
   - *Answer:*
27. **What unit tests will be written (Vitest / Pytest)?**
   - *Answer:*
28. **What Playwright E2E tests are required to prove this flow works?**
   - *Answer:*
29. **What screenshots and walkthrough video evidence must be captured?**
   - *Answer:*
30. **What commands in the daily command spine prove this chunk is complete?**
   - *Answer:*
