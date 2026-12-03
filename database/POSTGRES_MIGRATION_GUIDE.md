# OptiRoute AI — SQLite & Neon PostgreSQL Database Guide

## 1. Local Development (SQLite)
For local development, OptiRoute AI uses SQLite at `backend/optiroute.db`.
Keep your local `.env` using:
```env
ENVIRONMENT=development
DATABASE_URL=sqlite:///./optiroute.db
```
Start the backend from `backend/` so `./optiroute.db` always resolves to `backend/optiroute.db`:
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

## 2. Cloud Deployment (Neon PostgreSQL + Render)
1. Create a free PostgreSQL database on **Neon** (`https://neon.tech`).
2. Copy the Neon connection string and format it for SQLAlchemy + `psycopg2`:
   ```text
   postgresql+psycopg2://<USER>:<PASSWORD>@<HOST>/<DB_NAME>?sslmode=require
   ```
3. Never commit your Neon connection string or `.env` to GitHub. Store it only in **Render -> Environment Variables**:
   - `ENVIRONMENT=production`
   - `DATABASE_URL=postgresql+psycopg2://<USER>:<PASSWORD>@<HOST>/<DB_NAME>?sslmode=require`
   - `SECRET_KEY=<32+ char random secret>`
   - `ALLOWED_ORIGINS=https://<your-vercel-app>.vercel.app`
   - `REDIS_URL=<your-upstash-redis-url>`

## 3. Running the Safe Migration (When Ready)
1. **Dry-run (reads `backend/optiroute.db` only, writes nothing)**:
   ```bash
   cd backend
   python scripts/migrate_sqlite_to_postgres.py --source optiroute.db
   ```
2. **Execute migration into Neon PostgreSQL** (preserving all IDs, FKs, password hashes, timestamps, JSON, and resetting sequences):
   ```bash
   cd backend
   TARGET_DATABASE_URL="postgresql+psycopg2://<USER>:<PASSWORD>@<HOST>/<DB_NAME>?sslmode=require" \
     python scripts/migrate_sqlite_to_postgres.py --source optiroute.db --execute
   ```
3. **Verify parity between SQLite and Neon PostgreSQL**:
   ```bash
   cd backend
   TARGET_DATABASE_URL="postgresql+psycopg2://<USER>:<PASSWORD>@<HOST>/<DB_NAME>?sslmode=require" \
     python scripts/migrate_sqlite_to_postgres.py --source optiroute.db --verify-only
   ```
