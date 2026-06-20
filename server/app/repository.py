"""Data access layer: songs, lyrics, words, phrases and groups.

All functions take an open connection and manage their own commits so each
HTTP request is one transaction.
"""

import oracledb

from . import phrases as phrase_sync
from . import text


# --- Words ------------------------------------------------------------------
def ensure_words(conn, words: set[str]) -> dict[str, int]:
    """Insert any missing words and return a {word: w_id} map for all of them."""
    if not words:
        return {}
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO words (word) VALUES (:1)",
            [(w,) for w in words],
            batcherrors=True,  # tolerate duplicate-word unique violations
        )
    result: dict[str, int] = {}
    word_list = list(words)
    with conn.cursor() as cur:
        for i in range(0, len(word_list), 500):
            chunk = word_list[i : i + 500]
            binds = {f"w{j}": w for j, w in enumerate(chunk)}
            placeholders = ",".join(f":{k}" for k in binds)
            cur.execute(f"SELECT w_id, word FROM words WHERE word IN ({placeholders})", binds)
            for w_id, word in cur.fetchall():
                result[word] = w_id
    return result


def get_word_id(conn, word: str) -> int | None:
    with conn.cursor() as cur:
        cur.execute("SELECT w_id FROM words WHERE word = :w", {"w": text.normalise(word)})
        row = cur.fetchone()
        return row[0] if row else None


# --- Songs ------------------------------------------------------------------
def list_songs(conn) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT s.s_id, s.title, s.artist, s.album, s.release_year,
                   (SELECT COUNT(*) FROM word_occurrences o WHERE o.s_id = s.s_id) AS word_count
            FROM songs s
            ORDER BY s.title
            """
        )
        return [
            {
                "id": r[0],
                "title": r[1],
                "artist": r[2],
                "album": r[3],
                "release_year": r[4],
                "word_count": r[5],
            }
            for r in cur.fetchall()
        ]


def add_song(conn, song, lyrics: str) -> int:
    """Insert a song, ingest its words, then sync phrase occurrences for it."""
    with conn.cursor() as cur:
        s_id_var = cur.var(int)
        try:
            cur.execute(
                """
                INSERT INTO songs (title, artist, album, release_year)
                VALUES (:title, :artist, :album, :year)
                RETURNING s_id INTO :s_id
                """,
                {
                    "title": song.title,
                    "artist": song.artist,
                    "album": song.album,
                    "year": song.release_year,
                    "s_id": s_id_var,
                },
            )
        except oracledb.IntegrityError as exc:
            (error,) = exc.args
            if error.code == 1:  # ORA-00001 unique constraint
                raise ValueError("A song with this title and artist already exists.") from exc
            raise
        s_id = int(s_id_var.getvalue()[0])

    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO song_lyrics (s_id, content) VALUES (:s_id, :content)",
            {"s_id": s_id, "content": lyrics or ""},
        )

    _ingest_lyrics(conn, s_id, lyrics or "")
    # Teacher's requirement: a new song must update the phrase-occurrence table.
    phrase_sync.sync_phrases_for_song(conn, s_id)
    conn.commit()
    return s_id


def _ingest_lyrics(conn, s_id: int, lyrics: str) -> None:
    tokens = text.tokenize_song(lyrics)
    if not tokens:
        return
    word_ids = ensure_words(conn, {t.word for t in tokens})
    rows = [
        (s_id, word_ids[t.word], t.position, t.line_number, t.char_offset)
        for t in tokens
    ]
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO word_occurrences (s_id, w_id, w_position, line_number, char_offset)
            VALUES (:1, :2, :3, :4, :5)
            """,
            rows,
        )


def delete_song(conn, s_id: int) -> None:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM songs WHERE s_id = :s_id", {"s_id": s_id})
    conn.commit()


def get_lyrics(conn, song_ids: list[int]) -> list[dict]:
    if not song_ids:
        return []
    binds = {f"s{i}": v for i, v in enumerate(song_ids)}
    placeholders = ",".join(f":{k}" for k in binds)
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT s_id, content FROM song_lyrics WHERE s_id IN ({placeholders})",
            binds,
        )
        return [{"song_id": r[0], "content": r[1] or ""} for r in cur.fetchall()]


# --- Phrases ----------------------------------------------------------------
def list_phrases(conn) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute("SELECT p_id, phrase FROM phrases ORDER BY phrase")
        return [{"id": r[0], "text": r[1]} for r in cur.fetchall()]


def add_phrase(conn, phrase_text: str) -> int:
    phrase_text = phrase_text.strip()
    if not phrase_text:
        raise ValueError("Phrase text cannot be empty.")
    with conn.cursor() as cur:
        p_id_var = cur.var(int)
        try:
            cur.execute(
                "INSERT INTO phrases (phrase) VALUES (:p) RETURNING p_id INTO :pid",
                {"p": phrase_text, "pid": p_id_var},
            )
        except oracledb.IntegrityError as exc:
            (error,) = exc.args
            if error.code == 1:
                raise ValueError("This phrase already exists.") from exc
            raise
        p_id = int(p_id_var.getvalue()[0])
    # Teacher's requirement: a new phrase must update the phrase-occurrence table.
    phrase_sync.sync_song_for_phrase(conn, p_id, phrase_text)
    conn.commit()
    return p_id


def delete_phrase(conn, p_id: int) -> None:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM phrases WHERE p_id = :p", {"p": p_id})
    conn.commit()


# --- Groups -----------------------------------------------------------------
def list_groups(conn) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT g.g_id, g.name, w.word
            FROM word_groups g
            LEFT JOIN word_group_members m ON m.g_id = g.g_id
            LEFT JOIN words w ON w.w_id = m.w_id
            ORDER BY g.name, w.word
            """
        )
        groups: dict[int, dict] = {}
        for g_id, name, word in cur.fetchall():
            grp = groups.setdefault(g_id, {"id": g_id, "name": name, "items": []})
            if word is not None:
                grp["items"].append(word)
    return list(groups.values())


def add_group(conn, name: str) -> int:
    name = name.strip()
    if not name:
        raise ValueError("Group name cannot be empty.")
    with conn.cursor() as cur:
        g_id_var = cur.var(int)
        try:
            cur.execute(
                "INSERT INTO word_groups (name) VALUES (:n) RETURNING g_id INTO :gid",
                {"n": name, "gid": g_id_var},
            )
        except oracledb.IntegrityError as exc:
            (error,) = exc.args
            if error.code == 1:
                raise ValueError("A group with this name already exists.") from exc
            raise
        g_id = int(g_id_var.getvalue()[0])
    conn.commit()
    return g_id


def delete_group(conn, g_id: int) -> None:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM word_groups WHERE g_id = :g", {"g": g_id})
    conn.commit()


def add_word_to_group(conn, g_id: int, word: str) -> None:
    normalised = text.normalise(word.strip())
    if not normalised:
        raise ValueError("Word cannot be empty.")
    w_id = ensure_words(conn, {normalised})[normalised]
    with conn.cursor() as cur:
        try:
            cur.execute(
                "INSERT INTO word_group_members (g_id, w_id) VALUES (:g, :w)",
                {"g": g_id, "w": w_id},
            )
        except oracledb.IntegrityError as exc:
            (error,) = exc.args
            if error.code == 1:
                conn.rollback()
                return  # already a member – idempotent
            raise
    conn.commit()


def remove_word_from_group(conn, g_id: int, word: str) -> None:
    normalised = text.normalise(word.strip())
    with conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM word_group_members
            WHERE g_id = :g
              AND w_id = (SELECT w_id FROM words WHERE word = :w)
            """,
            {"g": g_id, "w": normalised},
        )
    conn.commit()
