# UI/UX Guardrails

- **Anti-AI-Slop Discipline**: Avoid generic purple gradients, cookie-cutter centered card grids, or cramped nested borders. Follow `design.md` and `design-studio.html`.
- **Responsive Verification**: Verify layout usability at both `375px` mobile and `1280px` desktop widths.
- **Complete Interactive States**: Every async view must render loading skeletons, clear empty states with a primary CTA, and recoverable error messages.
- **Real Data Discipline**: Never display static dummy numbers as live user metrics; wire Supabase and FastAPI endpoints end-to-end.
