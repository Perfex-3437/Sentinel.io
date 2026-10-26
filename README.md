# Sentinel.io

A monorepo for the Sentinel Security platform, split into a Next.js frontend and a FastAPI backend.

## Repository layout

```text
.
├── apps/
│   ├── backend/
│   │   ├── .env.example
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── requirements.txt
│   │   ├── models/
│   │   ├── routers/
│   │   └── workers/
│   └── frontend/
│       ├── app/
│       ├── lib/
│       ├── .env.local.example
│       ├── next.config.mjs
│       ├── package.json
│       └── tailwind.config.ts
├── README.md
├── package.json
└── .gitignore
```

## Backend (FastAPI)

The API lives under `apps/backend/` and is designed to run independently from the frontend.

```bash
cd apps/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Required environment variables for the backend include:

- `SUPABASE_URL`
- `SUPABASE_SERVICE_KEY`
- `CORS_ORIGINS`
- `LEMONSQUEEZY_WEBHOOK_SECRET`

## Frontend (Next.js + Tailwind)

The web app lives under `apps/frontend/` and is intended for deployment to Vercel.

```bash
cd apps/frontend
cp .env.local.example .env.local
npm install
npm run dev
```

Environment placeholders for the frontend include:

- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `NEXT_PUBLIC_API_BASE_URL`

## Deployment

### Frontend (Vercel)

1. Connect the repository to Vercel.
2. Set the project root to `apps/frontend`.
3. Add the required environment variables from `.env.local.example`.
4. Deploy using the default Next.js build configuration.

### Backend (Render or Railway)

1. Point the deployment service to `apps/backend`.
2. Use the Python runtime and install dependencies from `requirements.txt`.
3. Set the environment variables from `apps/backend/.env.example`.
4. Start the app with:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Notes

- The frontend and backend are intentionally isolated to avoid import and route conflicts at the repository root.
- The root `package.json` provides monorepo convenience scripts without forcing a single build context.
- Each app can be developed and deployed separately while sharing the same repository.
