# OmniGen AI — AI Generation Platform

Personal platform for generating images and videos with AI, consuming provider APIs directly without intermediaries.

## Architecture

```
omnigen-studio/
├── backend/               # FastAPI (Python)
│   ├── main.py            # Entry point
│   ├── config.py          # Settings
│   ├── database/          # SQLAlchemy models + engine
│   ├── schemas/           # Pydantic request/response schemas
│   ├── services/
│   │   ├── providers/     # Provider adapters (plug-in system)
│   │   │   ├── base.py    # Abstract interface
│   │   │   ├── registry.py
│   │   │   ├── kling.py
│   │   │   └── bytedance.py
│   │   ├── generation_service.py
│   │   └── file_service.py
│   ├── routers/           # API routes
│   ├── workers/           # Background polling
│   └── storage/outputs/   # Generated files
│
└── frontend/              # Next.js 15 (TypeScript)
    └── src/
        ├── app/           # Pages (generate, history, settings)
        ├── components/    # UI components
        ├── hooks/         # React hooks
        └── lib/           # API client, types, utilities
```

## Quick Start

### 1. Backend

```bash
cd backend
cp .env.example .env
# Add your API keys to .env
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Backend runs at: http://localhost:8000
API docs at: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: http://localhost:3000

## Provider API Keys

| Provider   | Get key at                                    | Env variable        |
|------------|-----------------------------------------------|---------------------|
| Kling AI   | https://app.klingai.com/global/dev/           | `KLING_API_KEY`     |
| ByteDance  | https://console.byteplus.com/                 | `BYTEDANCE_API_KEY` |

## Adding a New Provider

1. Create `backend/services/providers/your_provider.py`
2. Implement the `AIProvider` interface
3. Decorate with `@register_provider("your_provider")`
4. Import in `backend/services/providers/__init__.py`

That's it — no other code changes needed.

## API Endpoints

| Method   | Path                        | Description                    |
|----------|-----------------------------|--------------------------------|
| `GET`    | `/api/health`               | Health check                   |
| `GET`    | `/api/providers`            | List providers & models        |
| `POST`   | `/api/generate`             | Start generation               |
| `GET`    | `/api/jobs/{id}`            | Check job status               |
| `GET`    | `/api/jobs/{id}/stream`     | SSE status stream              |
| `GET`    | `/api/history`              | List history (paginated)       |
| `GET`    | `/api/history/{id}`         | Get generation details         |
| `DELETE` | `/api/history/{id}`         | Delete generation              |
| `GET`    | `/api/files/{filename}`     | Serve generated file           |

## Tech Stack

**Backend:** Python, FastAPI, SQLAlchemy (async), SQLite, httpx, Pydantic, tenacity  
**Frontend:** Next.js 15, React, TypeScript, TailwindCSS, Lucide Icons
