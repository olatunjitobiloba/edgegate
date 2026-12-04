# Chunk 3: Async Eval Engine, Pareto Simulator, Policy Export & Next.js 15 UI
- [ ] `backend/app/simulator.py`: Zero-LLM Pareto routing simulator + wasted-token accounting
- [ ] `backend/app/exporter.py`: SHA-256 signed `edgegate-policy.json` + Python/TypeScript router snippet generator
- [ ] `backend/app/runner.py`: Bounded `asyncio.Semaphore(5)` worker pool, exact-hash cache, OpenAI-compatible streaming adapter + deterministic fallback
- [ ] `web/app/page.tsx`: EdgeGate landing page
- [ ] `web/app/dashboard/page.tsx` + components: 30-sec RunAnywhere sandbox, Pareto curve SVG, 7-verdict breakdown, trace inspector, policy exporter, and custom project/run studio
