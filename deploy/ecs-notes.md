# Deploying to AWS ECS (dev / prod-like)

The `dev` profile is the prod-like configuration. These notes and the two
`ecs-task-def.*.json` templates are a starting point — replace every
`<ACCOUNT_ID>`, `<REGION>`, and `<TAG>` placeholder and wire up the IAM roles,
secrets, and networking below.

## Architecture

```
                    ┌──────────── ALB (HTTPS) ────────────┐
   internet ─────▶  │  /api/*  → backend target group     │
                    │  /*      → frontend target group     │
                    └──────────────────────────────────────┘
                          │                        │
                  ECS service (backend)    ECS service (frontend)
                  Fargate, port 8000        Fargate, nginx :80
                          │
                    RDS PostgreSQL          S3 (artifact uploads)
```

- **ALB path routing**: `/api/*` and `/healthz`/`/readyz` → backend target group
  (port 8000); everything else → frontend target group (port 80). The frontend
  nginx image also proxies `/api` internally, so same-origin is preserved either
  way — no CORS config needed.
- **Backend** runs `alembic upgrade head` on start (entrypoint) then uvicorn
  workers. First boot bootstraps the admin from `FIRST_ADMIN_*` secrets.
- **Frontend** is a static bundle served by nginx.

## IAM roles

1. **Execution role** (`pm-portal-ecs-execution`) — pull from ECR, write logs,
   and read the Secrets Manager entries referenced in `secrets[]`. Attach
   `AmazonECSTaskExecutionRolePolicy` plus a `secretsmanager:GetSecretValue`
   policy scoped to `pm-portal/*`.
2. **Backend task role** (`pm-portal-backend-task`) — the app's own AWS identity.
   Grant S3 access to the artifact bucket only (creds are NEVER in code or YAML —
   boto3 uses the task role):
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
       "Resource": "arn:aws:s3:::pm-portal-artifacts/*"
     }, {
       "Effect": "Allow",
       "Action": ["s3:ListBucket"],
       "Resource": "arn:aws:s3:::pm-portal-artifacts"
     }]
   }
   ```

## Secrets (AWS Secrets Manager)

The YAML holds only env-var *names*; the values live here and are injected via
the task definition `secrets[]` block:

| Secret path | Purpose |
|---|---|
| `pm-portal/database-url` | `postgresql+psycopg://user:pass@host:5432/db` (RDS) |
| `pm-portal/jwt-secret` | ≥32-byte random string for JWT signing |
| `pm-portal/first-admin-username` / `-password` | initial admin bootstrap |
| `pm-portal/jira-api-token` | Jira Cloud API token (matches `jira.api_token_env`) |
| `pm-portal/anthropic-api-key` | active AI provider key (matches `ai.providers.anthropic.api_key_env`) |

Switching AI provider = set `ai.provider` in `config/app-config.dev.yaml` and add
that provider's key secret (`openai-api-key` / `gemini-api-key`) under the same
env-var name the YAML declares, then redeploy.

## Config delivery

`config/app-config.dev.yaml` is baked into the backend image (or mounted from an
EFS access point / rendered by the entrypoint) at `/config`, selected by
`APP_ENV=dev`. `CONFIG_DIR=/config` is set explicitly in the task def.

## RDS

- PostgreSQL 16, same-VPC, security group allows 5432 only from the backend
  service SG. Store the connection string in `pm-portal/database-url`.
- Migrations run automatically on container start (`alembic upgrade head`).

## Health checks

- Container-level: shown in the task defs.
- ALB target groups: backend health path `/healthz` (liveness) — use `/readyz`
  for a DB-aware readiness gate if desired; frontend health path `/`.

## Smoke-test the prod-like images locally first

```bash
# Build the immutable images and run them with APP_ENV=dev against a local
# Postgres + real AWS creds/S3 (see docker-compose.dev.yml).
make dev-build
make dev-up
```

Verify: uploads land in S3 under the file-type prefixes; live Jira % appears
when the token is valid and degrades to manual when it is not.
