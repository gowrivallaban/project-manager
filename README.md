# Project Manager Portal

An interactive portal for project managers: project metadata, impacted
applications (SEAL IDs), meetings, solution-intent artifacts (C1–C4 diagrams,
API/Kafka specs), risks & blockers, milestones, a status log, and executive
updates — with role-based access, a live Jira-backed completion tracker,
PDF/Excel exports, context-aware `mailto:` employee contacts, and an **agentic AI
assistant**. Everything configurable is driven by YAML files outside the code.

## Highlights

- **Two roles** — Admin (full write) and User (read-only), enforced server-side.
- **Projects** with sortable landing page (created date, go-live date, RAG status)
  + search + RAG filter, and a live **work-completion tracker** (Jira or manual).
- **Sections per project**: Overview, Impacted Applications, Meetings (+ action
  items; overdue ones roll up to Risks), Solution Intents (S3-backed C1–C4 uploads
  keyed by file type), Risks & Blockers (linked to impacted apps), Milestones
  (Gantt), Status Log (auto RAG history + trend), Executive Update, Change History.
- **Exports** — PDF (WeasyPrint + charts) and Excel (openpyxl) per section.
- **AI assistant** — chat on the landing page + "Generate draft" (executive
  narrative) and "Draft with AI" (context-aware emails). Provider-switchable in
  YAML: **Anthropic / OpenAI / Gemini**. Admin write-actions require explicit
  human confirmation and are audited.
- **Audit trail** on every mutation (AI-confirmed writes flagged `via_ai`).
- **Two runtime modes**: `local` (Docker Desktop) and `dev` (prod-like, AWS ECS).

## Tech stack

- **Backend** — FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL, Pydantic v2, PyJWT,
  bcrypt, boto3, openpyxl, WeasyPrint, matplotlib, official Anthropic/OpenAI/Gemini SDKs.
- **Frontend** — React 18 + Vite + TypeScript, Ant Design 5, TanStack Query,
  Recharts, axios, react-router.

## Quick start (local mode)

Requires Docker Desktop.

```bash
cp .env.example .env          # optional: set ANTHROPIC_API_KEY to enable AI
make local-build              # build + start postgres, backend, frontend
make seed                     # demo users + 3 projects across the RAG spectrum
```

- Frontend: <http://localhost:5173>
- Backend API + docs: <http://localhost:8000/docs>
- Sign in as `admin` / `change-me-now` (or the seeded `viewer` / `change-me-now`).

Migrations run automatically on backend start. Other targets:

```bash
make logs      # tail backend logs
make migrate   # alembic upgrade head
make test      # run the pytest suite in-container
make down      # stop everything
```

## Configuration (YAML)

All tunables live in `config/app-config.local.yaml` and `config/app-config.dev.yaml`
(same schema, one per mode; selected by `APP_ENV`). These drive RAG statuses and
colors, meeting frequencies, diagram levels, epic/action/risk/milestone statuses,
which sections appear (and their order), landing sort options, storage prefixes and
upload limits, Jira, the AI provider/model, email templates, and exports.

**Secrets are never in YAML** — the YAML references environment-variable *names*
(e.g. `api_key_env: ANTHROPIC_API_KEY`); values come from `.env` locally and
Secrets Manager / the ECS task role in `dev`. `GET /api/config` returns a
sanitized whitelist only (a test asserts no secret, env-var name, bucket, path, or
model ID ever leaks to the browser).

### AI provider switching

Set `ai.provider` to `anthropic`, `openai`, or `gemini` in the active YAML and
provide the matching key env var. If the active provider's key is unset, the API
reports `ai.enabled: false` and the UI hides all AI affordances — the rest of the
portal is unaffected. Read tools run inline; admin write tools (create risk,
update RAG, add status note, create action item) stop the agent loop for a
Confirm/Cancel card and are audited with `via_ai=true`.

## Dev / prod-like mode

`dev` is the AWS-targeted profile: RDS PostgreSQL, S3 storage, live Jira, uvicorn
workers, nginx-served frontend. Smoke-test the immutable images locally:

```bash
make dev-build
make dev-up      # requires real DATABASE_URL + AWS creds in the environment
```

Deploying to ECS Fargate: see [`deploy/ecs-notes.md`](deploy/ecs-notes.md) and the
task-definition templates in [`deploy/`](deploy/).

## Testing

```bash
make test
```

The suite (pytest, in-container) covers authentication + the RBAC 403 matrix,
project sort/search + YAML RAG validation, audit + RAG-history side effects,
config sanitization (both profiles), manual progress math, storage key prefixes +
the path-traversal guard, the AI tool registry (viewers get no write tools; read
tools return seeded data), and the provider adapters (neutral ↔ each provider's
wire format; unknown provider fails fast).

## Repository layout

```
config/                     YAML config (local + dev profiles)
backend/app/
  api/routes/               FastAPI routers (auth, projects, sections, exports, ai, …)
  models/  schemas/         SQLAlchemy models + Pydantic schemas
  services/
    progress.py  jira/      hybrid completion tracker
    storage/                local + S3 adapters (keyed by file type)
    exports/                shared data gather → Excel / PDF / charts
    ai/                     provider adapters, agent loop, tools, prompts
  seed.py  bootstrap.py
backend/tests/              pytest suite
frontend/src/
  ai/                       ChatPanel, useChatStream (SSE), PendingActionCard
  components/  charts/  layouts/  pages/
deploy/                     ECS task-def templates + notes
PROGRESS.md                 phase-by-phase build status
```
