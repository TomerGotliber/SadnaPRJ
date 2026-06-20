# Architecture & Code Map

A concordance / lyrics-retrieval system. **Two tiers**: an existing
React/Next.js frontend (unchanged, TypeScript) and the new Python backend that
owns all data and logic, backed by **Oracle XE**.

## 1. System architecture

```mermaid
flowchart TB
    subgraph Browser["Browser — React / Next.js (TypeScript, unchanged)"]
        UI["ui.tsx<br/>panels: songs · search · results · groups · backup"]
        SVC["services (HTTP clients)<br/>data_apis · query_apis · import_export_apis"]
        PLOT["plot_export_apis<br/>(client-side canvas charts)"]
        UI --> SVC
        UI --> PLOT
    end

    subgraph Server["Python backend — FastAPI (server/app)"]
        MAIN["main.py<br/>28 /api endpoints, CORS, lifespan"]
        REPO["repository.py<br/>CRUD + song ingestion"]
        PHR["phrases.py<br/>phrase-occurrence SYNC + live match"]
        CONC["concordance.py<br/>search · index · statistics"]
        XML["xml_io.py<br/>backup export / restore import"]
        TXT["text.py<br/>tokenizer · verse/line/offset"]
        MOD["models.py (pydantic v1)"]
        SCH["schema.py — idempotent DDL"]
        DB["db.py — oracledb pool"]
        MAIN --> REPO & PHR & CONC & XML
        REPO --> TXT & PHR
        CONC --> TXT
        XML --> REPO
        REPO --> DB
        CONC --> DB
        PHR --> DB
        MAIN -. on startup .-> SCH
    end

    ORA[("Oracle XE<br/>FREEPDB1")]

    SVC -- "HTTP JSON<br/>localhost:8000" --> MAIN
    DB -- "python-oracledb (thin)" --> ORA
    SCH --> ORA
```

## 2. Entity-relationship model (the approved design)

```mermaid
erDiagram
    SONGS ||--o{ WORD_OCCURRENCES : has
    WORDS ||--o{ WORD_OCCURRENCES : appears_as
    SONGS ||--|| SONG_LYRICS : "raw text (additive)"
    SONGS ||--o{ PHRASE_OCCURRENCES : contains
    PHRASES ||--o{ PHRASE_OCCURRENCES : occurs_in
    WORD_GROUPS ||--o{ WORD_GROUP_MEMBERS : groups
    WORDS ||--o{ WORD_GROUP_MEMBERS : member_of

    SONGS { int s_id PK }
    WORDS { int w_id PK }
    WORD_OCCURRENCES { int s_id FK }
    PHRASES { int p_id PK }
    PHRASE_OCCURRENCES { int p_position }
    WORD_GROUPS { int g_id PK }
```

All FKs are `ON DELETE CASCADE`, so deleting a song or phrase cleans up its
occurrences automatically. `song_lyrics` is the one addition beyond the ER
diagram — a 1:1 CLOB holding raw text for full-song display.

## 3. The phrase-occurrence invariant (reviewer's note)

> "The phrase-occurrence table must always be up to date — whether I add a new
> phrase or a new song, the search runs and the table updates."

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant R as repository
    participant P as phrases (sync)
    participant DB as Oracle

    C->>API: POST /api/songs (lyrics)
    API->>R: add_song()
    R->>DB: insert song + tokens (word_occurrences)
    R->>P: sync_phrases_for_song(s_id)
    P->>DB: match EVERY phrase → insert phrase_occurrences
    Note over P,DB: new song picks up all existing phrases

    C->>API: POST /api/phrases (text)
    API->>R: add_phrase()
    R->>P: sync_song_for_phrase(p_id)
    P->>DB: match phrase in EVERY song → insert phrase_occurrences
    Note over P,DB: new phrase backfilled across all songs
```

The same matcher (`phrases.match_phrase_in_song`, reading only
`word_occurrences`) is the **live-query** alternative the reviewer mentioned, so
the stored table and an on-the-fly query can never disagree.

## 4. Request flow (a search)

```
ui.tsx → ConcordanceService.findWordOccurrences()
       → POST /api/concordance/word  { word, songIds, limit, contextWords }
       → main.concordance_word()
       → concordance.find_word_occurrences()
            ├─ load_song_docs(): read lyrics from Oracle, tokenize
            └─ build { text, data[{songTitle,verseNumber,before,match,after,...}], totalCount }
       → JSON back to the browser → rendered in the Results panel
```
