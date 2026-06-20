# Concordance backend (Python + FastAPI + Oracle)

This is the Python backend for the lyrics concordance / retrieval project. It
replaces the old in-browser SQLite logic: all data now lives in **Oracle XE**
and is served over HTTP to the existing React/Next.js frontend (`/src`).

- Language: **Python 3.10+**, FastAPI
- Database: **Oracle XE** via `python-oracledb` (thin mode — no Oracle client needed)
- Schema: matches the approved ER diagram (Songs, Words, Word_Occurrences,
  Word_Groups, Word_Group_Members, Phrases, Phrase_Occurrences) plus a 1:1
  `song_lyrics` table holding the raw text.

## 1. Prerequisites

- An Oracle XE / Free instance running locally (e.g. the `gvenzl/oracle-xe`
  Docker image or a native install), reachable at `localhost:1521`.
- A database user/schema for the app, e.g.:

  ```sql
  CREATE USER concordance IDENTIFIED BY concordance;
  GRANT CONNECT, RESOURCE TO concordance;
  ALTER USER concordance QUOTA UNLIMITED ON USERS;
  ```

## 2. Configure

```bash
cd server
cp .env.example .env      # then edit credentials / DSN
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`.env` keys:

| Key                | Example                  | Meaning                          |
| ------------------ | ------------------------ | -------------------------------- |
| `ORACLE_USER`      | `concordance`            | DB user                          |
| `ORACLE_PASSWORD`  | `concordance`            | DB password                      |
| `ORACLE_DSN`       | `localhost:1521/XEPDB1`  | Easy-connect `host:port/service` |
| `API_CORS_ORIGINS` | `*`                      | Allowed frontend origins         |

## 3. Run

```bash
cd server
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

The tables are created automatically on first startup (idempotent). The
frontend talks to `http://localhost:8000` by default (`NEXT_PUBLIC_API_BASE`).

Interactive API docs: <http://localhost:8000/docs>.

## 4. How the phrase-occurrence table stays in sync

Per the reviewer's note, `phrase_occurrences` must always be current — whether a
**new phrase** or a **new song** is added, the match search runs and the table
is updated:

- Adding a song (`POST /api/songs`) ingests its words, then
  `phrases.sync_phrases_for_song` scans the new song against **every** phrase.
- Adding a phrase (`POST /api/phrases`) triggers
  `phrases.sync_song_for_phrase`, scanning the new phrase against **every** song.
- Deleting a song or phrase removes its rows via `ON DELETE CASCADE`.
- An XML restore rebuilds everything through the same code path, so the
  invariant survives backups too.

The reviewer also noted the matching can be done **live** instead of stored.
That same logic lives in `phrases.match_phrase_in_song`, which reads only
`word_occurrences` — so the stored table and the live query can never diverge.

## 5. Project layout

```
server/app/
  main.py          FastAPI app + every HTTP endpoint
  config.py        env / .env loading
  db.py            oracledb connection pool + helpers
  schema.py        idempotent DDL (the ER diagram)
  text.py          tokeniser + verse/line/offset logic
  models.py        Pydantic request models (match the frontend payloads)
  repository.py    CRUD + song ingestion
  phrases.py       phrase-occurrence synchronisation (the reviewer's note)
  concordance.py   search / index / statistics
  xml_io.py        XML backup (export) and restore (import)
```
