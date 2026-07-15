# SRMS M.A.T.E. AI — Product Requirements

## Original Problem Statement
Build SRMS M.A.T.E. AI (Machine Asset Tracking & Equipment Management) for hospitals: role-based auth, machine inventory with QR codes, dashboard with KPIs/charts, maintenance module, floating AI chatbot with RAG on manuals, notifications, reports, department views, analytics, settings. Clean healthcare UI (white/blue/teal, glassmorphism).

## User Choices (Feb 2026)
- Stack: FastAPI + MongoDB + React (approved substitution for Node/PostgreSQL)
- LLM: Emergent Universal Key with Claude Sonnet 4.5
- Auth: JWT-based custom auth
- Aesthetic: Professional healthcare (design_agent-picked palette: Manrope + IBM Plex Sans; slate-900 sidebar, sky-700/teal-600 accents)

## User Personas
- **Admin** — full access, user & machine management, analytics, reports
- **Biomedical Engineer** — maintenance, repairs, service reports, QR scans
- **Hospital Staff** — search, availability, requests

## Architecture
- Backend: `/app/backend/server.py`, `auth_utils.py`, `seed_data.py`. Motor async MongoDB. JWT via PyJWT + bcrypt. Emergent LLM via `emergentintegrations`.
- Frontend: React 19 + Tailwind + shadcn/ui + Recharts + Framer/CSS animations. Router in `App.js`, protected routes, AuthContext, Layout with sidebar+topnav+floating AIChat.

## Phase 1 — Delivered (Feb 2026)
- ✅ JWT auth (register/login/logout/me) with 3 roles, httpOnly cookies, seeded admin+engineer+staff
- ✅ Machine Inventory (12 seeded devices) CRUD + search/filter (dept, status, query)
- ✅ Machine Detail page with QR code (via api.qrserver.com), health score, all fields
- ✅ Dashboard: 6 KPI cards, Bar (dept), Donut (status), Line (maintenance trend), Fleet Health card
- ✅ Floating AI Chatbot (glassmorphism panel) — Claude Sonnet 4.5 with hospital inventory context
- ✅ Split-screen login page with hospital hero image
- ✅ Full testing_agent_v3 pass (backend 100%, frontend 95%)

## Phase 2a — Delivered (Feb 2026): Maintenance Module
- ✅ 8 seeded records (preventive/corrective/emergency), engineer, parts, cost, hours
- ✅ New `/maintenance` page: summary tiles + type filter + colored badges + table
- ✅ MaintenanceDialog: machine picker, dynamic parts sub-form, resulting status + health score slider, next-maintenance date
- ✅ Machine Detail page: Maintenance History section + "Log Maintenance" CTA
- ✅ RBAC enforced (only admin/engineer create; admin only deletes; staff read-only)
- ✅ Machine auto-updates: last_maintenance_date, next_maintenance_date, status, health_score
- ✅ AI Chatbot now also reads recent maintenance context
- ✅ Dashboard trend now driven by actual records
- ✅ testing_agent_v3: 100% backend + 100% frontend

## Phase 2b — Delivered (Feb 2026): Machine CRUD + Alerts + Reports + Manuals RAG
- ✅ Full Machine Dialog (Add/Edit) — all fields, admin/engineer create, admin delete
- ✅ Alerts Bell in top navbar — badge count + grouped panel (overdue, breakdowns, warranty, upcoming); auto-refresh every 60s
- ✅ Reports page (`/reports`) — Inventory, Maintenance, Cost Analysis in CSV/Excel/PDF (openpyxl + reportlab)
- ✅ Equipment Manuals — upload PDF per machine, pypdf text extraction, keyword-based RAG retrieval
- ✅ AI Chatbot auto-cites manual sources: "(Source: filename, page N)"
- ✅ testing_agent_v3 after fixes: 100% backend (23/23) + 100% frontend

## Phase 3 — Delivered (Feb 2026): Assignments + Manual Preview + QR Scanner + Dark Mode
- ✅ `/api/users` endpoint + `assigned_staff_name` enrichment on all machine paths (list/detail/POST/PUT)
- ✅ MachineDialog "Assigned Staff" is a proper Select of users (name + role)
- ✅ AIChat returns `{reply, sources[]}`; source chips render under assistant replies as `filename · p.N`
- ✅ PDF Preview Modal — click a source chip → inline iframe opens the manual at exact `#page=N`
- ✅ Manual PDFs now stored in MongoDB GridFS (bucket `manuals_fs`) via motor
- ✅ `/scan` page with html5-qrcode camera scanner — decodes `SRMS|<code>|<name>` payload and navigates to machine profile
- ✅ Dark Mode toggle in top navbar — CSS-variable driven, localStorage-persisted, covers all pages/dialogs
- ✅ testing_agent_v3: 17/17 pytest + 100% frontend flows after retest

## Phase 4 — Delivered (Feb 2026): Digest + Voice + Photos + My Assignments
- ✅ `/api/digest` (admin-only) returning totals + sections (overdue, upcoming, warranty, open repairs, week cost/hours)
- ✅ New `/digest` page with 4 stat tiles, week cost & engineer-hours highlight, 4 clickable sections, copy-as-text
- ✅ `?assigned_to_me=true` filter on `/api/machines` + role-conditional sidebar nav
- ✅ New `/my-assignments` page for engineers/staff — filtered inventory of only their assigned machines
- ✅ `/api/uploads/image` (multipart, GridFS-backed) + public `/api/uploads/{id}` serve for thumbnails
- ✅ `ImageUploader` component with file picker + native camera capture + drag-and-drop
- ✅ MaintenanceDialog swaps text-URL field for real photo uploader; MachineDetail history shows thumbnails
- ✅ AI Chat: mic button (Web SpeechRecognition) auto-transcribes and sends; TTS toggle reads replies aloud
- ✅ testing_agent_v3: 14/14 backend + 100% frontend for Phase 4 flows

## Phase 2 — Deferred Backlog (Prioritized)

### P0 (next up)
- **Maintenance Module**: create/list/edit records (preventive/corrective/emergency), engineer/date/parts/cost/images/signature
- **AMC & Warranty Reminders**: auto-notifications for expiring warranties, upcoming maintenance
- **CSV/PDF Export** on inventory & reports

### P1
- Departments deep-view (per-dept detail: machines, availability, health score, upcoming)
- Notifications center (real-time bell dropdown)
- Reports (Machine Inventory, Maintenance, Cost Analysis) with PDF/Excel/CSV export
- Add Machine form (dialog with all fields)
- Analytics deep-dive (downtime, failure reasons, monthly expenditure)

### P2
- RAG on equipment manuals (upload PDFs, vector search, citations in AI answers)
- Settings (hospital info, user management, audit logs, email notifications)
- Dark mode
- Password reset flow (email link)
- QR code scanner (mobile camera integration)
- Image/manual uploads (object storage integration)

## Files
- Backend: `server.py`, `auth_utils.py`, `seed_data.py`, `.env` (JWT_SECRET, ADMIN_*, EMERGENT_LLM_KEY, CORS)
- Frontend pages: `Login.jsx`, `Register.jsx`, `Dashboard.jsx`, `Inventory.jsx`, `MachineDetail.jsx`
- Frontend components: `Layout.jsx` (sidebar + topnav), `AIChat.jsx`, `ProtectedRoute.jsx`
- Design guide: `/app/design_guidelines.json`
- Test credentials: `/app/memory/test_credentials.md`
