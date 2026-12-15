# VIA — Virtual Intelligence Agents

VIA is an AI-powered digital-team platform. A user submits a task; the CEO agent selects specialist departments; agents produce coordinated outputs; and the platform can prepare generated applications for explicitly authorized publishing and deployment.

> **Status:** Phase 6 foundation. Capabilities are under active development. A healthy API or successful CI run does not by itself prove every generated application is production-ready.

## Current capabilities

- FastAPI service with authentication and protected task endpoints
- CEO strategy and specialist-agent orchestration
- Agent context exchange, execution tracing, and persistent memory
- Backend and frontend project-generation components
- Generated-project syntax/build checks
- GitHub publishing and Render deployment adapters
- PostgreSQL persistence, Redis, and Celery worker integration
- WebSocket events, meeting APIs, templates, and project file browser

## Architecture

```text
User
  |
  v
FastAPI API + Authentication
  |
  v
CEO Strategy / Task Routing
  |
  v
Specialist Agents <--> Inter-Agent Context Bus
  |
  v
Generated Project + Verification
  |
  +--> User-authorized GitHub publishing
  |
  +--> User-authorized deployment adapter
  |
  v
Execution Report / Job History
```

## Repository layout

```text
backend/
  agents/       Specialist agents and CEO
  auth/         Authentication and authorization
  core/         LLM, orchestration, generation, verification, integrations
  database/     Persistence layer
  middleware/   Request middleware
  routers/      Feature routers
  tasks/        Celery tasks
tests/          Automated tests
projects/       Local generated-project workspace (not committed)
```

## Local development

Requirements: Python 3.11+, Docker Engine with Compose, and (optionally) Node.js for generated frontend builds.

1. Create local configuration:

   ```bash
   cp .env.example .env
   ```

2. Replace all placeholder values in `.env`. Generate a JWT secret with:

   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

3. Start the services:

   ```bash
   docker compose up --build
   ```

4. Open the API at `http://localhost:8000` and Swagger at `http://localhost:8000/docs`.

PostgreSQL, Redis, and pgAdmin are bound to loopback by default. For remote administration, use an SSH tunnel rather than exposing database or administration ports publicly.

To run the API outside Docker, install the root dependency file and start the service:

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

## LLM provider

VIA uses NVIDIA NIM as its preferred primary model provider when `NVIDIA_NIM_API_KEY` is configured. The provider uses NVIDIA's OpenAI-compatible `POST /v1/chat/completions` endpoint and defaults to `nvidia/nemotron-3.5-lightning-30b-a3b`. If the NIM request fails, VIA tries enabled fallback providers in this order: Anthropic, Gemini, Groq, then local Ollama.

Configure `USE_NVIDIA_NIM=true`, `NVIDIA_NIM_API_KEY`, and optionally `NVIDIA_NIM_MODEL`, `NVIDIA_NIM_URL`, `NVIDIA_NIM_TEMPERATURE`, and `NVIDIA_NIM_MAX_TOKENS`. Leave the key empty to keep NIM inactive and use the configured fallback chain. Claude and Gemini are optional; they are not required when NIM is configured.

See the [NVIDIA NIM API reference](https://docs.nvidia.com/nim/large-language-models/latest/api-reference.html) and the [Nemotron 3.5 Lightning model endpoint](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b).
## Task-aware model router

VIA selects a preferred model by task type and risk, then falls back through configured providers if the preferred provider is unavailable or returns an error.

- CEO planning, architecture, security review, complex debugging, and final review prefer Claude (ANTHROPIC_MODEL, default claude-opus-5-5).
- Frontend, backend, database, routine implementation, and documentation tasks prefer NVIDIA NIM (default nvidia/nemotron-3.5-lightning-30b-a3b).
- General tasks use NVIDIA NIM by default; high-risk keywords and long prompts prefer Claude.
- Fallback order after the preferred provider: NVIDIA NIM, Anthropic, Gemini, Groq, then local Ollama, skipping providers without configured credentials (Ollama remains the local final fallback).
- Routing is deterministic and logged with task type, preferred provider, model, and selection reason. Logs never include API keys.

Configure USE_NVIDIA_NIM=true and NVIDIA_NIM_API_KEY; configure USE_ANTHROPIC=true and ANTHROPIC_API_KEY to enable Claude routing. Use VIA_MODEL_ROUTING_MODE=auto for task-aware routing, or nvidia / claude to force a preferred provider. A forced preference still falls back if that provider is not configured or fails. Provider keys must be stored in local or deployment secrets, never committed.

The router is a preference and fallback policy, not a guarantee that the selected provider was used. Check provider-selection logs and inference tests to confirm actual execution. NVIDIA's API uses the OpenAI-compatible chat-completions endpoint; see https://docs.api.nvidia.com/nim/reference/llm-apis. Anthropic model IDs are versioned; see https://platform.claude.com/docs/en/models/overview.

## Environment and secrets

- Never commit `.env`, API tokens, database credentials, JWT secrets, or private keys.
- Set unique strong `POSTGRES_PASSWORD`, `PGADMIN_PASSWORD`, and `JWT_SECRET_KEY` values.
- Configure `CORS_ALLOWED_ORIGINS` with exact trusted browser origins in production.
- Set LLM provider keys only in the deployment platform's secret manager.
- GitHub publishing and deployment are external side effects and must be explicitly requested and authorized.

## Tests and CI

Run:

```bash
pip install -r requirements.txt
pip install pytest pytest-asyncio
pytest tests/ -v --tb=short
```

GitHub Actions runs the test suite, backend lint, and Docker build on pull requests targeting `main`. Passing these checks is necessary but not sufficient for end-to-end acceptance; generated apps must also be exercised in an isolated test environment and checked through their live health endpoints.

## Deployment

- `Dockerfile` and `docker-compose.yml`: containerized self-hosted deployment.
- `render.yaml`: optional Render blueprint for the API, worker, database, and Redis.
- `docs/DEPLOYMENT.md`: deployment notes.

Do not apply infrastructure changes to a live environment without reviewing the proposed diff, secrets, data migrations, and rollback plan first.

## Product roadmap

The long-term roadmap includes stronger automated repair, database provisioning, additional language support, collaboration, mobile generation, voice interaction, and custom model workflows. These items should be considered complete only after automated acceptance tests demonstrate the complete user journey.
