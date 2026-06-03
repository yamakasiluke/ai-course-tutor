# AI Course Tutor

A mobile-first AI tutor for low-income teen students. The app teaches core school subjects with short guided explanations, hint-first homework support, practice generation, progress tracking, and provider routing across DeepSeek, OpenAI, and Anthropic.

The first implementation is intentionally runnable without API keys. When provider keys are missing, the backend uses an offline scaffold tutor so students still get a safe next step instead of a broken screen.

## Stack

- Web: Next.js, React, Tailwind CSS, lucide-react, PWA service worker
- API: FastAPI, Pydantic, LangGraph-compatible tutor workflow, LiteLLM provider gateway, LlamaIndex chunking, OpenTelemetry-ready service boundaries
- Data services: in-memory MVP store, with Docker services for Postgres/pgvector and Redis
- Providers: DeepSeek for low-cost tutoring, OpenAI/Anthropic for harder reasoning or safety-sensitive routing

## Quick Start

```bash
cp .env.example .env
make install-api
make install-web
make dev-api
```

In another terminal:

```bash
make dev-web
```

Open `http://localhost:3000`.

## Provider Keys

Add keys to `.env` to enable real model calls:

```bash
DEEPSEEK_API_KEY=...
OPENAI_API_KEY=...
ANTHROPIC_API_KEY=...
```

Model names are environment variables because provider catalogs change. If a provider model is unavailable, the API falls back to the local scaffold tutor and includes a provider note in the response.

## API

- `POST /api/chat`: streams tutor responses as server-sent events.
- `POST /api/practice`: creates practice items for a subject and skill.
- `POST /api/grade`: returns lightweight rubric feedback.
- `GET /api/progress/:student_id`: returns sessions, mastery, weak skills, and budget usage.
- `POST /api/admin/content`: adds UTF-8 curriculum content to the in-memory retriever.

## Safety Defaults

- Minor-safe posture with deterministic pre-screening before provider calls.
- Academic integrity requests switch to coaching mode.
- Blocked or escalation responses are handled locally.
- Student data is minimal in the MVP and in-memory by default.

## Tests

```bash
make test-api
npm run build:web
```

## Production Next Steps

- Replace the in-memory progress store with Postgres tables and Redis budget counters.
- Add pgvector-backed retrieval for uploaded curriculum.
- Add provider-specific eval suites with Ragas and LangSmith/OpenTelemetry traces.
- Add teacher and guardian dashboards before any large school rollout.
