## db-project-public — Song Lyrics Concordance

A concordance / retrieval system for song lyrics.

The project has **two parts**:

- **Backend** — Python + FastAPI, storing data in **Oracle** (via
  `python-oracledb`, thin mode). All data and query logic lives here.
  See [server/README.md](server/README.md).
- **Frontend** — the existing React / Next.js UI, which now calls the Python
  backend over HTTP instead of using an in-browser database.

### 1. Start the backend (Python + Oracle)

```bash
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # then edit ORACLE_USER / ORACLE_PASSWORD / ORACLE_DSN
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Tables are created automatically on first start. Full details (including a
one-line Docker Oracle) are in [server/README.md](server/README.md).

### 2. Start the frontend (React / Next.js)

Prerequisites: Node.js 18.18+ (recommended 20+), npm.

```bash
npm ci
# Point the UI at the backend (defaults to http://localhost:8000 if omitted):
echo "NEXT_PUBLIC_API_BASE=http://localhost:8000" > .env.local
npm run dev
# App runs at http://localhost:9002
```

### Architecture notes

- The React UI talks to the backend through thin HTTP-client services in
  [src/backend/apis/](src/backend/apis/) (`data_apis.ts`, `query_apis.ts`,
  `import_export_apis.ts`) plus the shared helper `http.ts`. Plot rendering
  (`plot_export_apis.ts`) stays client-side (HTML canvas).
- The database schema follows the approved design document; see the schema
  table in [server/README.md](server/README.md).
- `phrase_occurrences` is kept up to date automatically: adding a song indexes
  all phrases into it, and adding a phrase indexes it across all songs (per the
  reviewer's note).
- XML backups remain compatible with the existing `backup.xml` format and can be
  imported/exported from the "Backup & Recovery" screen.
