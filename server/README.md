# Concordance backend (Python + FastAPI + Oracle)

Python rewrite of the original in-browser TypeScript/SQLite backend. All data
and query logic now runs server-side in Python against an Oracle database, using
[python-oracledb](https://python-oracledb.readthedocs.io/) in **thin mode** (no
Oracle Instant Client required).

## Layout

```
server/
  requirements.txt
  .env.example          # copy to .env and fill in your Oracle credentials
  app/
    config.py           # env-var configuration (+ tiny .env loader)
    db.py               # connection pool, schema DDL, query helpers
    text_utils.py       # tokenization (matches the original exactly)
    repository.py       # songs/words/occurrences/groups/phrases data layer
    concordance.py      # search / index / statistics logic
    xml_io.py           # XML backup import/export (backup.xml compatible)
    main.py             # FastAPI app + HTTP endpoints + CORS
```

## Prerequisites

- Python 3.11+
- An Oracle database you can reach. Any of these work:
  - Oracle Database 23ai Free / XE running locally (e.g. via Docker)
  - A university / cloud Oracle instance
- A schema/user the app can create tables in.

### Quick Oracle via Docker (optional)

```bash
docker run -d --name oracle-free -p 1521:1521 \
  -e ORACLE_PWD=concordance \
  container-registry.oracle.com/database/free:latest
# DSN for the example user below: localhost:1521/FREEPDB1
```

## Setup

```bash
cd server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env: set ORACLE_USER / ORACLE_PASSWORD / ORACLE_DSN
```

Example `.env` for a local Oracle Free PDB:

```
ORACLE_USER=concordance
ORACLE_PASSWORD=concordance
ORACLE_DSN=localhost:1521/FREEPDB1
CORS_ORIGINS=http://localhost:9002
```

The tables (and a helper view) are created automatically on startup if they
don't already exist — no manual DDL step needed.

## Run

```bash
# from the server/ directory, with the venv active
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive API docs are then available at http://localhost:8000/docs.

## How the front end talks to it

The React app (repo root) calls this backend through thin TypeScript HTTP-client
services in `src/backend/apis/`. Point them at this server with:

```
# in the repo root, e.g. .env.local for Next.js
NEXT_PUBLIC_API_BASE=http://localhost:8000
```

If unset, the client defaults to `http://localhost:8000`.

## Schema (matches the approved design document)

| Table                | Columns                                                                 |
|----------------------|------------------------------------------------------------------------|
| `songs`              | s_id (PK), title, artist, album, release_year; UNIQUE(title, artist)   |
| `words`              | w_id (PK), word; UNIQUE(word)                                           |
| `word_occurrences`   | s_id (FK), w_id (FK), w_position, line_number, char_offset, paragraph_number; PK(s_id, w_position) |
| `word_groups`        | g_id (PK), name; UNIQUE(name)                                           |
| `word_group_members` | g_id (FK), w_id (FK); PK(g_id, w_id)                                    |
| `phrases`            | p_id (PK), phrase; UNIQUE(phrase)                                       |
| `phrase_occurrences` | s_id (FK), p_id (FK), p_position; PK(s_id, p_id, p_position)            |

All foreign keys use `ON DELETE CASCADE`. `paragraph_number` is kept in
`word_occurrences` (beyond the minimal ERD) to power the structural
"verse / line-within-verse" queries required by the spec.

## Phrase occurrences stay up to date (teacher's note)

Per the reviewer's comment, `phrase_occurrences` is always kept current:

- **Adding a song** indexes every existing phrase into the new song.
- **Adding a phrase** indexes it across every existing song.

Both happen inside the same transaction as the insert (see
`repository._index_all_phrases_in_song` and `_index_phrase_in_all_songs`), so
the table can never drift out of sync. The underlying `word_occurrences` table
is also available if you ever want to verify matches with a live query instead.
