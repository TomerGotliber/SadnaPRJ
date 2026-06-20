"""Data + query repository (Oracle).

Python port of the original ``engine_sqlite.ts`` service. Every public function
returns plain dicts/lists shaped exactly like the JSON the React client already
expects (``id``, ``song_id``, ``position`` …), so the front end is unchanged.

Phrase indexing follows the approved design *and* the teacher's note: the
``phrase_occurrences`` table is kept current automatically — adding a song
indexes every existing phrase into it, and adding a phrase indexes it across
every existing song.
"""
from __future__ import annotations

from typing import Any

import oracledb

from .db import bind_in, fetch_all, get_connection
from .text_utils import split_line, tokenize_text


# ==========================================================================
# Songs
# ==========================================================================
def get_songs() -> list[dict[str, Any]]:
    """List songs with a computed word_count (LEFT JOIN over occurrences)."""
    rows = fetch_all(
        """
        SELECT s.s_id AS id, s.title, s.artist, s.album, s.release_year,
               COALESCE(wc.cnt, 0) AS word_count
        FROM   songs s
        LEFT JOIN (
            SELECT s_id, COUNT(*) AS cnt
            FROM   word_occurrences
            GROUP  BY s_id
        ) wc ON wc.s_id = s.s_id
        ORDER  BY LOWER(s.title)
        """
    )
    for r in rows:
        r["id"] = int(r["id"])
        r["word_count"] = int(r["word_count"])
        if r["release_year"] is not None:
            r["release_year"] = int(r["release_year"])
    return rows


def add_song(song: dict[str, Any], lyric_content: str) -> None:
    """Insert a song, index its words, then index all phrases into it.

    ``position`` (w_position) is a global monotonically-increasing counter
    across all songs, matching the original behaviour.
    """
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            sid_var = cur.var(oracledb.NUMBER)
            cur.execute(
                """
                INSERT INTO songs (title, artist, album, release_year)
                VALUES (:title, :artist, :album, :release_year)
                RETURNING s_id INTO :sid
                """,
                {
                    "title": song.get("title"),
                    "artist": song.get("artist"),
                    "album": song.get("album"),
                    "release_year": song.get("release_year"),
                    "sid": sid_var,
                },
            )
            song_id = int(sid_var.getvalue()[0])

            cur.execute(
                "SELECT COALESCE(MAX(w_position), -1) + 1 FROM word_occurrences"
            )
            position = int(cur.fetchone()[0])

            current_paragraph = 1
            lines_in_paragraph = 0

            for line_idx, line in enumerate(lyric_content.split("\n")):
                if line.strip() == "":
                    if lines_in_paragraph > 0:
                        current_paragraph += 1
                        lines_in_paragraph = 0
                    continue
                lines_in_paragraph += 1

                line_lower = line.lower()
                current_line_offset = 0
                for word_raw in split_line(line):
                    word_text = word_raw.lower()
                    char_offset = line_lower.find(word_text, current_line_offset)
                    current_line_offset = char_offset + len(word_raw)

                    word_id = _get_or_create_word(cur, word_text)
                    cur.execute(
                        """
                        INSERT INTO word_occurrences
                            (s_id, w_id, w_position, line_number,
                             char_offset, paragraph_number)
                        VALUES (:s, :w, :p, :line, :off, :para)
                        """,
                        {
                            "s": song_id,
                            "w": word_id,
                            "p": position,
                            "line": line_idx + 1,
                            "off": char_offset,
                            "para": current_paragraph,
                        },
                    )
                    position += 1

            _index_all_phrases_in_song(conn, song_id)
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def delete_song(song_id: int) -> None:
    # ON DELETE CASCADE removes word/phrase occurrences automatically.
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM songs WHERE s_id = :id", {"id": song_id})
        conn.commit()


def _get_or_create_word(cur, word_text: str) -> int:
    cur.execute("SELECT w_id FROM words WHERE word = :w", {"w": word_text})
    row = cur.fetchone()
    if row:
        return int(row[0])
    wid_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO words (word) VALUES (:w) RETURNING w_id INTO :wid",
        {"w": word_text, "wid": wid_var},
    )
    return int(wid_var.getvalue()[0])


# ==========================================================================
# Phrases
# ==========================================================================
def get_phrases() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT p_id AS id, phrase AS text FROM phrases ORDER BY LOWER(phrase)")
    for r in rows:
        r["id"] = int(r["id"])
    return rows


def add_phrase(text: str) -> None:
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            pid_var = cur.var(oracledb.NUMBER)
            cur.execute(
                "INSERT INTO phrases (phrase) VALUES (:p) RETURNING p_id INTO :pid",
                {"p": text, "pid": pid_var},
            )
            phrase_id = int(pid_var.getvalue()[0])
            _index_phrase_in_all_songs(conn, phrase_id, text)
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def delete_phrase(phrase_id: int) -> None:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM phrases WHERE p_id = :id", {"id": phrase_id})
        conn.commit()


def _song_words(conn, song_id: int) -> list[tuple[str, int]]:
    """All (lowercased word, position) for a song, in reading order."""
    cur = conn.cursor()
    cur.execute(
        """
        SELECT w.word, o.w_position
        FROM   word_occurrences o
        JOIN   words w ON w.w_id = o.w_id
        WHERE  o.s_id = :s
        ORDER  BY o.w_position
        """,
        {"s": song_id},
    )
    return [(str(r[0]).lower(), int(r[1])) for r in cur.fetchall()]


def _match_positions(words: list[tuple[str, int]], phrase_words: list[str]) -> list[int]:
    """Sliding-window match; returns the start position of each occurrence."""
    if not phrase_words:
        return []
    out: list[int] = []
    n, m = len(words), len(phrase_words)
    for i in range(0, n - m + 1):
        if all(words[i + j][0] == phrase_words[j] for j in range(m)):
            out.append(words[i][1])
    return out


def _index_all_phrases_in_song(conn, song_id: int) -> None:
    """Index every existing phrase into a single (new) song."""
    cur = conn.cursor()
    cur.execute("SELECT p_id, phrase FROM phrases")
    phrases = cur.fetchall()
    if not phrases:
        return
    words = _song_words(conn, song_id)
    ins = conn.cursor()
    for p_id, phrase_text in phrases:
        phrase_words = [t.lower() for t in tokenize_text(str(phrase_text))]
        for pos in _match_positions(words, phrase_words):
            ins.execute(
                "INSERT INTO phrase_occurrences (s_id, p_id, p_position) "
                "VALUES (:s, :p, :pos)",
                {"s": song_id, "p": int(p_id), "pos": pos},
            )


def _index_phrase_in_all_songs(conn, phrase_id: int, phrase_text: str) -> None:
    """Index a single (new) phrase across every existing song."""
    cur = conn.cursor()
    cur.execute("SELECT s_id FROM songs")
    song_ids = [int(r[0]) for r in cur.fetchall()]
    phrase_words = [t.lower() for t in tokenize_text(phrase_text)]
    if not phrase_words:
        return
    ins = conn.cursor()
    for sid in song_ids:
        words = _song_words(conn, sid)
        for pos in _match_positions(words, phrase_words):
            ins.execute(
                "INSERT INTO phrase_occurrences (s_id, p_id, p_position) "
                "VALUES (:s, :p, :pos)",
                {"s": sid, "p": phrase_id, "pos": pos},
            )


# ==========================================================================
# Groups
# ==========================================================================
def get_groups() -> list[dict[str, Any]]:
    groups = fetch_all("SELECT g_id AS id, name FROM word_groups ORDER BY LOWER(name)")
    with get_connection() as conn:
        cur = conn.cursor()
        for g in groups:
            g["id"] = int(g["id"])
            cur.execute(
                """
                SELECT w.word
                FROM   word_group_members m
                JOIN   words w ON w.w_id = m.w_id
                WHERE  m.g_id = :g
                """,
                {"g": g["id"]},
            )
            g["items"] = [str(r[0]) for r in cur.fetchall()]
    return groups


def add_group(name: str) -> None:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO word_groups (name) VALUES (:n)", {"n": name})
        conn.commit()


def delete_group(group_id: int) -> None:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM word_groups WHERE g_id = :id", {"id": group_id})
        conn.commit()


def add_item_to_group(group_id: int, item: str) -> None:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT w_id FROM words WHERE word = :w", {"w": item.lower()})
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f'Word "{item}" not found in the dictionary. '
                "Add a song with this word first."
            )
        word_id = int(row[0])
        # INSERT-if-absent (Oracle has no "INSERT OR IGNORE").
        cur.execute(
            """
            INSERT INTO word_group_members (g_id, w_id)
            SELECT :g, :w FROM dual
            WHERE NOT EXISTS (
                SELECT 1 FROM word_group_members WHERE g_id = :g AND w_id = :w
            )
            """,
            {"g": group_id, "w": word_id},
        )
        conn.commit()


def delete_item_from_group(group_id: int, item: str) -> None:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT w_id FROM words WHERE word = :w", {"w": item.lower()})
        row = cur.fetchone()
        if row is None:
            return
        word_id = int(row[0])
        cur.execute(
            "DELETE FROM word_group_members WHERE g_id = :g AND w_id = :w",
            {"g": group_id, "w": word_id},
        )
        conn.commit()


# ==========================================================================
# Queries
# ==========================================================================
def get_lyrics_for_songs(song_ids: list[int]) -> list[dict[str, Any]]:
    """Reconstruct full lyrics text per song from word positions/line numbers."""
    if not song_ids:
        return []
    results: list[dict[str, Any]] = []
    with get_connection() as conn:
        cur = conn.cursor()
        for song_id in song_ids:
            cur.execute(
                """
                SELECT w.word, o.line_number
                FROM   word_occurrences o
                JOIN   words w ON w.w_id = o.w_id
                WHERE  o.s_id = :s
                ORDER  BY o.w_position
                """,
                {"s": song_id},
            )
            rows = cur.fetchall()
            if not rows:
                results.append({"song_id": song_id, "content": ""})
                continue
            content_parts: list[str] = []
            current_line = 1
            is_first_word = True
            for word, line_number in rows:
                line = int(line_number)
                while current_line < line:
                    content_parts.append("\n")
                    current_line += 1
                    is_first_word = True
                if not is_first_word:
                    content_parts.append(" ")
                content_parts.append(str(word))
                is_first_word = False
            results.append({"song_id": song_id, "content": "".join(content_parts)})
    return results


def get_full_word_list(song_ids: list[int]) -> list[dict[str, Any]]:
    if not song_ids:
        return []
    placeholder, binds = bind_in("s", song_ids)
    rows = fetch_all(
        f"""
        SELECT w.word, o.w_position AS position
        FROM   word_occurrences o
        JOIN   words w ON w.w_id = o.w_id
        WHERE  o.s_id IN ({placeholder})
        ORDER  BY o.w_position
        """,
        binds,
    )
    return [{"word": str(r["word"]), "position": int(r["position"])} for r in rows]


def get_full_word_list_by_song(song_ids: list[int]) -> list[dict[str, Any]]:
    if not song_ids:
        return []
    placeholder, binds = bind_in("s", song_ids)
    rows = fetch_all(
        f"""
        SELECT w.word, o.w_position AS position, o.s_id AS song_id,
               s.title AS song_title
        FROM   word_occurrences o
        JOIN   words w ON w.w_id = o.w_id
        JOIN   songs s ON s.s_id = o.s_id
        WHERE  o.s_id IN ({placeholder})
        ORDER  BY o.s_id, o.w_position
        """,
        binds,
    )
    return [
        {
            "word": str(r["word"]),
            "position": int(r["position"]),
            "song_id": int(r["song_id"]),
            "song_title": str(r["song_title"]),
        }
        for r in rows
    ]


def search_word_positions(word: str, song_ids: list[int]) -> list[dict[str, Any]]:
    if not song_ids:
        return []
    placeholder, binds = bind_in("s", song_ids)
    binds["word"] = word.lower()
    rows = fetch_all(
        f"""
        SELECT o.s_id AS song_id, o.w_position AS position, s.title AS song_title
        FROM   word_occurrences o
        JOIN   words w ON w.w_id = o.w_id
        JOIN   songs s ON s.s_id = o.s_id
        WHERE  w.word = :word AND o.s_id IN ({placeholder})
        ORDER  BY o.s_id, o.w_position
        """,
        binds,
    )
    return [
        {
            "song_id": int(r["song_id"]),
            "position": int(r["position"]),
            "song_title": str(r["song_title"]),
        }
        for r in rows
    ]


def locate_word_by_relative_index(
    song_ids: list[int], paragraph_num: int, relative_line_num: int, word_pos_in_line: int
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    with get_connection() as conn:
        cur = conn.cursor()
        for song_id in song_ids:
            cur.execute(
                """
                SELECT DISTINCT line_number
                FROM   word_occurrences
                WHERE  s_id = :s AND paragraph_number = :para
                ORDER  BY line_number
                """,
                {"s": song_id, "para": paragraph_num},
            )
            lines = [int(r[0]) for r in cur.fetchall()]
            if len(lines) < relative_line_num:
                continue
            global_line = lines[relative_line_num - 1]

            cur.execute(
                """
                SELECT s_id, position, word, song_title FROM (
                    SELECT o.s_id AS s_id, o.w_position AS position,
                           w.word AS word, s.title AS song_title,
                           ROW_NUMBER() OVER (
                               PARTITION BY o.s_id, o.paragraph_number, o.line_number
                               ORDER BY o.w_position
                           ) AS word_position_in_line
                    FROM   word_occurrences o
                    JOIN   words w ON w.w_id = o.w_id
                    JOIN   songs s ON s.s_id = o.s_id
                    WHERE  o.paragraph_number = :para
                      AND  o.line_number = :line
                      AND  o.s_id = :s
                )
                WHERE word_position_in_line = :wp
                """,
                {"para": paragraph_num, "line": global_line, "s": song_id, "wp": word_pos_in_line},
            )
            row = cur.fetchone()
            if row:
                results.append(
                    {
                        "song_id": int(row[0]),
                        "position": int(row[1]),
                        "word": str(row[2]),
                        "song_title": str(row[3]),
                    }
                )
    return results


def locate_word_by_absolute_position_in_song(
    song_ids: list[int], index: int
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    with get_connection() as conn:
        cur = conn.cursor()
        for song_id in song_ids:
            cur.execute(
                """
                SELECT o.s_id AS song_id, w.word, o.w_position AS position,
                       o.paragraph_number, s.title AS song_title
                FROM   word_occurrences o
                JOIN   words w ON w.w_id = o.w_id
                JOIN   songs s ON s.s_id = o.s_id
                WHERE  o.s_id = :s
                ORDER  BY o.w_position
                OFFSET :off ROWS FETCH NEXT 1 ROWS ONLY
                """,
                {"s": song_id, "off": index - 1},
            )
            row = cur.fetchone()
            if row:
                out.append(
                    {
                        "song_id": int(row[0]),
                        "word": str(row[1]),
                        "position": int(row[2]),
                        "paragraph_number": int(row[3]),
                        "song_title": str(row[4]),
                    }
                )
    return out


def get_word_index_structural(word: str, song_ids: list[int]) -> list[dict[str, Any]]:
    if not song_ids:
        return []
    placeholder, binds = bind_in("s", song_ids)
    binds["word"] = word.lower()
    rows = fetch_all(
        f"""
        SELECT
            wo.s_id AS song_id,
            wo.paragraph_number AS paragraph_number,
            (
                SELECT COUNT(DISTINCT w3.line_number) FROM word_occurrences w3
                WHERE w3.s_id = wo.s_id
                  AND w3.paragraph_number = wo.paragraph_number
                  AND w3.line_number <= wo.line_number
            ) AS relative_line,
            (
                SELECT COUNT(*) FROM word_occurrences w2
                WHERE w2.s_id = wo.s_id
                  AND w2.paragraph_number = wo.paragraph_number
                  AND w2.line_number = wo.line_number
                  AND w2.w_position <= wo.w_position
            ) AS word_pos_in_line,
            s.title AS song_title
        FROM word_occurrences wo
        JOIN words w ON w.w_id = wo.w_id
        JOIN songs s ON s.s_id = wo.s_id
        WHERE w.word = :word AND wo.s_id IN ({placeholder})
        ORDER BY wo.s_id, wo.paragraph_number, relative_line, wo.w_position
        """,
        binds,
    )
    return [
        {
            "song_id": int(r["song_id"]),
            "paragraph_number": int(r["paragraph_number"]),
            "relative_line": int(r["relative_line"]),
            "word_pos_in_line": int(r["word_pos_in_line"]),
            "song_title": str(r["song_title"]),
        }
        for r in rows
    ]


def search_phrase_occurrences(phrase_id: int, song_ids: list[int]) -> list[dict[str, Any]]:
    """Read phrase positions from the precomputed phrase_occurrences table."""
    if not song_ids:
        return []
    placeholder, binds = bind_in("s", song_ids)
    binds["pid"] = phrase_id
    rows = fetch_all(
        f"""
        SELECT po.s_id AS song_id, po.p_position AS position,
               s.title AS song_title, p.phrase AS phrase_text
        FROM   phrase_occurrences po
        JOIN   songs s ON s.s_id = po.s_id
        JOIN   phrases p ON p.p_id = po.p_id
        WHERE  po.p_id = :pid AND po.s_id IN ({placeholder})
        ORDER  BY po.s_id, po.p_position
        """,
        binds,
    )
    return [
        {
            "song_id": int(r["song_id"]),
            "position": int(r["position"]),
            "song_title": str(r["song_title"]),
            "phrase_text": str(r["phrase_text"]),
        }
        for r in rows
    ]


def _song_word_rows(conn, song_id: int) -> list[dict[str, Any]]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT w.word, o.w_position, o.line_number, o.paragraph_number
        FROM   word_occurrences o
        JOIN   words w ON w.w_id = o.w_id
        WHERE  o.s_id = :s
        ORDER  BY o.w_position
        """,
        {"s": song_id},
    )
    return [
        {
            "word": str(r[0]),
            "position": int(r[1]),
            "line_number": int(r[2]),
            "paragraph_number": int(r[3]),
        }
        for r in cur.fetchall()
    ]


def get_word_context(
    song_id: int, position: int, context_words: int = 5
) -> dict[str, Any] | None:
    with get_connection() as conn:
        words = _song_word_rows(conn, song_id)
    if not words:
        return None
    target_index = next((i for i, w in enumerate(words) if w["position"] == position), -1)
    if target_index == -1:
        return None
    target = words[target_index]
    in_verse = [w for w in words if w["paragraph_number"] == target["paragraph_number"]]
    word_position_in_verse = (
        next(i for i, w in enumerate(in_verse) if w["position"] == position) + 1
    )
    start = max(0, target_index - context_words)
    end = min(len(words) - 1, target_index + context_words)
    return {
        "before": [w["word"] for w in words[start:target_index]],
        "match": [words[target_index]["word"]],
        "after": [w["word"] for w in words[target_index + 1 : end + 1]],
        "line_number": words[target_index]["line_number"],
        "paragraph_number": words[target_index]["paragraph_number"],
        "word_position_in_song": target_index + 1,
        "word_position_in_verse": word_position_in_verse,
    }


def get_phrase_context(
    song_id: int, position: int, phrase_length: int, context_words: int = 5
) -> dict[str, Any] | None:
    with get_connection() as conn:
        words = _song_word_rows(conn, song_id)
    if not words:
        return None
    start_index = next((i for i, w in enumerate(words) if w["position"] == position), -1)
    if start_index == -1:
        return None
    end_index = start_index + phrase_length - 1
    start = max(0, start_index - context_words)
    end = min(len(words) - 1, end_index + context_words)
    target = words[start_index]
    in_verse = [w for w in words if w["paragraph_number"] == target["paragraph_number"]]
    word_position_in_verse = (
        next(i for i, w in enumerate(in_verse) if w["position"] == position) + 1
    )
    return {
        "before": [w["word"] for w in words[start:start_index]],
        "match": [w["word"] for w in words[start_index : end_index + 1]],
        "after": [w["word"] for w in words[end_index + 1 : end + 1]],
        "line_number": words[start_index]["line_number"],
        "paragraph_number": words[start_index]["paragraph_number"],
        "word_position_in_song": start_index + 1,
        "word_position_in_verse": word_position_in_verse,
    }


# ==========================================================================
# Bulk export / import (used by the XML backup feature)
# ==========================================================================
def export_data() -> dict[str, Any]:
    songs = fetch_all(
        "SELECT s_id AS id, title, artist, album, release_year FROM songs"
    )
    for s in songs:
        s["id"] = int(s["id"])
        if s["release_year"] is not None:
            s["release_year"] = int(s["release_year"])
    phrases = fetch_all("SELECT p_id AS id, phrase AS text FROM phrases")
    for p in phrases:
        p["id"] = int(p["id"])
    words = fetch_all("SELECT w_id AS id, word FROM words")
    for w in words:
        w["id"] = int(w["id"])
    word_occurrences = fetch_all(
        """
        SELECT s_id AS song_id, w_id AS word_id, w_position AS position,
               line_number, char_offset, paragraph_number
        FROM word_occurrences
        """
    )
    for o in word_occurrences:
        for k in ("song_id", "word_id", "position", "line_number", "char_offset", "paragraph_number"):
            o[k] = int(o[k])
    phrase_occurrences = fetch_all(
        "SELECT s_id AS song_id, p_id AS phrase_id, p_position AS position "
        "FROM phrase_occurrences"
    )
    for o in phrase_occurrences:
        for k in ("song_id", "phrase_id", "position"):
            o[k] = int(o[k])
    return {
        "songs": songs,
        "phrases": phrases,
        "wordGroups": get_groups(),
        "words": words,
        "wordOccurrences": word_occurrences,
        "phraseOccurrences": phrase_occurrences,
    }


def import_data(data: dict[str, Any]) -> None:
    from .db import restart_identity

    songs = data.get("songs") or []
    phrases = data.get("phrases") or []
    word_groups = data.get("wordGroups") or []
    words = data.get("words") or []
    word_occurrences = data.get("wordOccurrences") or []
    phrase_occurrences = data.get("phraseOccurrences") or []

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            for tbl in (
                "word_group_members",
                "word_groups",
                "phrase_occurrences",
                "phrases",
                "word_occurrences",
                "words",
                "songs",
            ):
                cur.execute(f"DELETE FROM {tbl}")

            if songs:
                cur.executemany(
                    "INSERT INTO songs (s_id, title, artist, album, release_year) "
                    "VALUES (:id, :title, :artist, :album, :release_year)",
                    [
                        {
                            "id": s["id"],
                            "title": s.get("title"),
                            "artist": s.get("artist"),
                            "album": s.get("album"),
                            "release_year": s.get("release_year"),
                        }
                        for s in songs
                    ],
                )
            if phrases:
                cur.executemany(
                    "INSERT INTO phrases (p_id, phrase) VALUES (:id, :text)",
                    [{"id": p["id"], "text": p.get("text")} for p in phrases],
                )
            if word_groups:
                cur.executemany(
                    "INSERT INTO word_groups (g_id, name) VALUES (:id, :name)",
                    [{"id": g["id"], "name": g.get("name")} for g in word_groups],
                )
            if words:
                cur.executemany(
                    "INSERT INTO words (w_id, word) VALUES (:id, :word)",
                    [{"id": w["id"], "word": w.get("word")} for w in words],
                )
            if word_occurrences:
                cur.executemany(
                    "INSERT INTO word_occurrences "
                    "(s_id, w_id, w_position, line_number, char_offset, paragraph_number) "
                    "VALUES (:song_id, :word_id, :position, :line_number, :char_offset, :paragraph_number)",
                    [
                        {
                            "song_id": o["song_id"],
                            "word_id": o["word_id"],
                            "position": o["position"],
                            "line_number": o.get("line_number") or 1,
                            "char_offset": o.get("char_offset") or 0,
                            "paragraph_number": o.get("paragraph_number") or 1,
                        }
                        for o in word_occurrences
                    ],
                )
            if phrase_occurrences:
                cur.executemany(
                    "INSERT INTO phrase_occurrences (s_id, p_id, p_position) "
                    "VALUES (:song_id, :phrase_id, :position)",
                    [
                        {
                            "song_id": o["song_id"],
                            "phrase_id": o["phrase_id"],
                            "position": o["position"],
                        }
                        for o in phrase_occurrences
                    ],
                )

            # Rehydrate group membership by resolving each item word -> w_id.
            for g in word_groups:
                for item in g.get("items") or []:
                    cur.execute(
                        "SELECT w_id FROM words WHERE word = :w", {"w": item.lower()}
                    )
                    row = cur.fetchone()
                    if row is None:
                        continue
                    cur.execute(
                        """
                        INSERT INTO word_group_members (g_id, w_id)
                        SELECT :g, :w FROM dual
                        WHERE NOT EXISTS (
                            SELECT 1 FROM word_group_members
                            WHERE g_id = :g AND w_id = :w
                        )
                        """,
                        {"g": g["id"], "w": int(row[0])},
                    )

            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # Advance identity columns past the imported ids to avoid future collisions.
    def _max_plus_one(rows: list[dict[str, Any]]) -> int:
        return (max((int(r["id"]) for r in rows), default=0)) + 1

    restart_identity("songs", "s_id", _max_plus_one(songs))
    restart_identity("words", "w_id", _max_plus_one(words))
    restart_identity("word_groups", "g_id", _max_plus_one(word_groups))
    restart_identity("phrases", "p_id", _max_plus_one(phrases))
