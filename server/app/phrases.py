"""Phrase-occurrence synchronisation.

This module implements the teacher's requirement:

    "You created a table of phrase occurrences. You must make sure this table is
     ALWAYS up to date. Whether I add a new phrase or add a new song, this
     search must run and the table must be updated."

So whenever a song is added we scan it against every stored phrase, and
whenever a phrase is added we scan it against every stored song, writing the
results into ``phrase_occurrences``. Deletes are handled by ON DELETE CASCADE.

(The alternative she mentioned — computing phrase matches live from
``word_occurrences`` with a query instead of a table — is also available via
:func:`match_phrase_in_song`, which both this sync and the live concordance
endpoint reuse, so the two paths can never diverge.)
"""

from . import text


def _song_word_stream(conn, s_id: int) -> list[str]:
    """Ordered list of lower-cased words for a song, from WORD_OCCURRENCES."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT w.word
            FROM word_occurrences o
            JOIN words w ON w.w_id = o.w_id
            WHERE o.s_id = :s_id
            ORDER BY o.w_position
            """,
            {"s_id": s_id},
        )
        return [row[0] for row in cur.fetchall()]


def match_phrase_in_song(conn, s_id: int, phrase_tokens: list[str]) -> list[int]:
    """Return the 0-based start indices where the phrase occurs in the song.

    This is the "live query" form: it reads only WORD_OCCURRENCES, so it works
    with or without the materialised phrase_occurrences table.
    """
    stream = _song_word_stream(conn, s_id)
    return text.find_subsequence(stream, phrase_tokens)


def _insert_occurrences(conn, s_id: int, p_id: int, starts: list[int]) -> None:
    if not starts:
        return
    rows = [(s_id, p_id, position) for position in range(1, len(starts) + 1)]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO phrase_occurrences (s_id, p_id, p_position) VALUES (:1, :2, :3)",
            rows,
        )


def sync_phrases_for_song(conn, s_id: int) -> int:
    """Recompute phrase_occurrences for a single song across all phrases.

    Called after a song is added/ingested. Returns the number of rows written.
    """
    with conn.cursor() as cur:
        cur.execute("DELETE FROM phrase_occurrences WHERE s_id = :s_id", {"s_id": s_id})
        cur.execute("SELECT p_id, phrase FROM phrases")
        phrases = cur.fetchall()

    total = 0
    stream = _song_word_stream(conn, s_id)
    for p_id, phrase in phrases:
        tokens = text.tokenize_words(phrase)
        starts = text.find_subsequence(stream, tokens)
        _insert_occurrences(conn, s_id, p_id, starts)
        total += len(starts)
    return total


def sync_song_for_phrase(conn, p_id: int, phrase: str) -> int:
    """Recompute phrase_occurrences for a single phrase across all songs.

    Called after a phrase is added. Returns the number of rows written.
    """
    tokens = text.tokenize_words(phrase)
    with conn.cursor() as cur:
        cur.execute("DELETE FROM phrase_occurrences WHERE p_id = :p_id", {"p_id": p_id})
        cur.execute("SELECT s_id FROM songs")
        song_ids = [row[0] for row in cur.fetchall()]

    total = 0
    for s_id in song_ids:
        stream = _song_word_stream(conn, s_id)
        starts = text.find_subsequence(stream, tokens)
        _insert_occurrences(conn, s_id, p_id, starts)
        total += len(starts)
    return total
