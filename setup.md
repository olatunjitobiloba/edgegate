# IKSF Setup & Chunk Playbook

## 1. Environment & Prerequisites
- Node.js 20+
- Python 3.11+
- Supabase account & project (or local Supabase CLI)
- Docker Desktop

## 2. First 60 Minutes Checklist
1. Review `founder-vision.md`, `prd.md`, and `roadmap.md`.
2. Set up local environment:
   ```bash
   # Web frontend
   cd web
   cp .env.example .env.local
   npm install

   # Python backend
   cd ../backend
   cp .env.example .env
   python -m venv venv
   # Windows: .\venv\Scripts\activate | Mac/Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Initialize Supabase schema by running `schema.sql` in the Supabase SQL editor.
4. Update `progress-tracker.md` with setup completion.

## 3. Chunk Execution Flow
1. **Branch**: `git checkout -b chunk/[number]-[short-slug]`
2. **Plan**: Complete the 30-question chunk gate in `docs/chunks/chunk[number].md`.
3. **Implement**: Code feature with TypeScript strictness and Python type hints.
4. **Verify**: Run `npm run build`, `npm run typecheck`, and `pytest`.
5. **Evidence**: Capture screenshots and Playwright test traces.
6. **Hand off**: Update `progress-tracker.md` and submit chunk review notes.
