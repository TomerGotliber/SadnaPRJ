"""Search, indexing and statistics over the concordance database.

Context windows (before/match/after) are rebuilt from the stored raw lyrics
using the same tokeniser as ingestion, so positions stay aligned with
WORD_OCCURRENCES. Aggregate statistics are computed in Oracle with SQL.
"""

from dataclasses import dataclass

from . import text
from .text import Token


@dataclass
class SongDoc:
    s_id: int
    title: str
    tokens: list[Token]


# --- Loading & filters ------------------------------------------------------
def _all_song_ids(conn) -> list[int]:
    with conn.cursor() as cur:
        cur.execute("SELECT s_id FROM songs")
        return [r[0] for r in cur.fetchall()]


def _resolve_ids(conn, song_ids: list[int]) -> list[int]:
    return song_ids if song_ids else _all_song_ids(conn)


def _in_binds(values, prefix: str):
    binds = {f"{prefix}{i}": v for i, v in enumerate(values)}
    placeholders = ",".join(f":{k}" for k in binds) or "NULL"
    return placeholders, binds


def load_song_docs(conn, song_ids: list[int]) -> list[SongDoc]:
    ids = _resolve_ids(conn, song_ids)
    if not ids:
        return []
    placeholders, binds = _in_binds(ids, "s")
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT s.s_id, s.title, l.content
            FROM songs s
            LEFT JOIN song_lyrics l ON l.s_id = s.s_id
            WHERE s.s_id IN ({placeholders})
            ORDER BY s.title
            """,
            binds,
        )
        docs = []
        for s_id, title, content in cur.fetchall():
            docs.append(SongDoc(s_id=s_id, title=title, tokens=text.tokenize_song(content or "")))
    return docs


def _occurrence(title: str, tokens: list[Token], index: int, span: int, length: int = 1) -> dict:
    before, match, after = text.context_window(tokens, index, span, length)
    head = tokens[index]
    return {
        "songTitle": title,
        "lineNumber": head.line_number,
        "verseNumber": head.verse_number,
        "wordPositionInSong": head.position,
        "wordPositionInVerse": head.position_in_verse,
        "word": " ".join(match),
        "before": before,
        "match": match,
        "after": after,
    }


# --- Word / phrase / group search ------------------------------------------
def find_word_occurrences(conn, word: str, song_ids: list[int], limit: int, context: int) -> dict:
    target = text.normalise(word)
    docs = load_song_docs(conn, song_ids)
    data: list[dict] = []
    total = 0
    for doc in docs:
        for i, tok in enumerate(doc.tokens):
            if tok.word == target:
                total += 1
                if len(data) < limit:
                    data.append(_occurrence(doc.title, doc.tokens, i, context))
    summary = f'Found {total} occurrence(s) of "{word}" in {len(docs)} song(s).'
    return {"text": summary, "data": data, "totalCount": total}


def find_phrase_occurrences(conn, phrase_id: int, song_ids: list[int], limit: int, context: int) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT phrase FROM phrases WHERE p_id = :p", {"p": phrase_id})
        row = cur.fetchone()
    if not row:
        return {"text": "Phrase not found.", "data": [], "totalCount": 0}
    phrase = row[0]
    tokens = text.tokenize_words(phrase)

    # Scope to songs the maintained phrase_occurrences table says contain it.
    ids = _resolve_ids(conn, song_ids)
    placeholders, binds = _in_binds(ids, "s")
    binds["p"] = phrase_id
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT s_id, COUNT(*) FROM phrase_occurrences
            WHERE p_id = :p AND s_id IN ({placeholders})
            GROUP BY s_id
            """,
            binds,
        )
        counts = {r[0]: r[1] for r in cur.fetchall()}

    total = sum(counts.values())
    data: list[dict] = []
    for doc in load_song_docs(conn, list(counts.keys())):
        starts = text.find_subsequence([t.word for t in doc.tokens], tokens)
        for i in starts:
            if len(data) < limit:
                data.append(_occurrence(doc.title, doc.tokens, i, context, length=len(tokens)))
    summary = f'Found {total} occurrence(s) of phrase "{phrase}" in {len(counts)} song(s).'
    return {"text": summary, "data": data, "totalCount": total}


def find_group_occurrences(conn, group_items: list[str], song_ids: list[int], limit: int, context: int) -> dict:
    targets = {text.normalise(w) for w in group_items}
    docs = load_song_docs(conn, song_ids)
    data: list[dict] = []
    total = 0
    for doc in docs:
        for i, tok in enumerate(doc.tokens):
            if tok.word in targets:
                total += 1
                if len(data) < limit:
                    data.append(_occurrence(doc.title, doc.tokens, i, context))
    summary = f"Found {total} occurrence(s) of {len(targets)} group word(s) in {len(docs)} song(s)."
    return {"text": summary, "data": data, "totalCount": total}


# --- Word dictionary / index views -----------------------------------------
def show_all_words_distinct(conn, song_ids: list[int], limit: int) -> str:
    ids = _resolve_ids(conn, song_ids)
    if not ids:
        return "No songs selected."
    placeholders, binds = _in_binds(ids, "s")
    binds["lim"] = limit
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT word FROM (
                SELECT DISTINCT w.word
                FROM word_occurrences o JOIN words w ON w.w_id = o.w_id
                WHERE o.s_id IN ({placeholders})
                ORDER BY w.word
            ) WHERE ROWNUM <= :lim
            """,
            binds,
        )
        words = [r[0] for r in cur.fetchall()]
    header = f"=== Distinct words ({len(words)} shown) ===\n"
    return header + "\n".join(words) if words else "No words found."


def show_all_words_index(conn, song_ids: list[int], limit: int) -> str:
    docs = load_song_docs(conn, song_ids)
    index: dict[str, list[str]] = {}
    for doc in docs:
        for tok in doc.tokens:
            index.setdefault(tok.word, []).append(
                f"{doc.title}:v{tok.verse_number}:l{tok.line_number}:#{tok.position}"
            )
    lines = []
    for word in sorted(index)[:limit]:
        refs = index[word]
        lines.append(f"{word} ({len(refs)}): " + "; ".join(refs[:20]))
    header = f"=== Word index ({len(lines)} words) ===\n"
    return header + "\n".join(lines) if lines else "No words found."


def show_word_index(conn, word: str, song_ids: list[int], index_mode: str, limit: int) -> str:
    target = text.normalise(word)
    docs = load_song_docs(conn, song_ids)
    lines: list[str] = []
    for doc in docs:
        for tok in doc.tokens:
            if tok.word == target:
                if index_mode == "structural":
                    lines.append(
                        f"{doc.title}: verse {tok.verse_number}, line {tok.line_number}, "
                        f"word {tok.position_in_verse} in verse"
                    )
                else:  # technical / word position
                    lines.append(
                        f"{doc.title}: position {tok.position} "
                        f"(line {tok.line_number}, char {tok.char_offset})"
                    )
                if len(lines) >= limit:
                    break
    if not lines:
        return f'No occurrences of "{word}" found.'
    return f'=== Index for "{word}" ({len(lines)}) ===\n' + "\n".join(lines)


def locate_word_by_index(conn, index_str: str, song_ids: list[int], index_mode: str, context: int) -> dict:
    docs = load_song_docs(conn, song_ids)
    data: list[dict] = []

    if index_mode == "word":
        try:
            target_pos = int(index_str.strip())
        except ValueError:
            return {"text": "Invalid word index.", "data": [], "totalCount": 0}
        for doc in docs:
            for i, tok in enumerate(doc.tokens):
                if tok.position == target_pos:
                    data.append(_occurrence(doc.title, doc.tokens, i, context))
        label = f"word position {target_pos}"
    else:  # structural: "verse,line,wordInLine"
        parts = [p.strip() for p in index_str.split(",")]
        if len(parts) != 3 or not all(p.isdigit() for p in parts):
            return {"text": "Use the format verse,line,word.", "data": [], "totalCount": 0}
        verse, line_in_verse, word_in_line = (int(p) for p in parts)
        for doc in docs:
            tok_index = _structural_lookup(doc.tokens, verse, line_in_verse, word_in_line)
            if tok_index is not None:
                data.append(_occurrence(doc.title, doc.tokens, tok_index, context))
        label = f"verse {verse}, line {line_in_verse}, word {word_in_line}"

    text_out = (
        f"Found {len(data)} word(s) at {label}." if data else f"No word found at {label}."
    )
    return {"text": text_out, "data": data, "totalCount": len(data)}


def _structural_lookup(tokens: list[Token], verse: int, line_in_verse: int, word_in_line: int):
    """Resolve (verse, line-within-verse, word-within-line) to a token index."""
    verse_lines = sorted({t.line_number for t in tokens if t.verse_number == verse})
    if line_in_verse < 1 or line_in_verse > len(verse_lines):
        return None
    target_line = verse_lines[line_in_verse - 1]
    line_tokens = [i for i, t in enumerate(tokens) if t.line_number == target_line]
    if word_in_line < 1 or word_in_line > len(line_tokens):
        return None
    return line_tokens[word_in_line - 1]


# --- Statistics -------------------------------------------------------------
def get_stats(conn, song_ids: list[int]) -> dict:
    ids = _resolve_ids(conn, song_ids)
    placeholders, binds = _in_binds(ids, "s")
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT s.title, COUNT(o.w_position) AS cnt
            FROM songs s LEFT JOIN word_occurrences o ON o.s_id = s.s_id
            WHERE s.s_id IN ({placeholders})
            GROUP BY s.title ORDER BY cnt DESC
            """,
            binds,
        )
        data = [{"song": r[0], "count": r[1]} for r in cur.fetchall()]
    total = sum(d["count"] for d in data)
    lines = [f"{d['song']}: {d['count']} words" for d in data]
    summary = f"=== Word count by song (total {total}) ===\n" + "\n".join(lines)
    return {"text": summary, "data": data}


def get_word_frequency(conn, song_ids: list[int], limit: int) -> str:
    result = get_most_used_words(conn, song_ids, limit)
    return result["text"]


def get_most_used_words(conn, song_ids: list[int], limit: int) -> dict:
    ids = _resolve_ids(conn, song_ids)
    placeholders, binds = _in_binds(ids, "s")
    binds["lim"] = limit
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT word, cnt FROM (
                SELECT w.word, COUNT(*) AS cnt
                FROM word_occurrences o JOIN words w ON w.w_id = o.w_id
                WHERE o.s_id IN ({placeholders})
                GROUP BY w.word ORDER BY cnt DESC, w.word
            ) WHERE ROWNUM <= :lim
            """,
            binds,
        )
        rows = cur.fetchall()
        cur.execute(
            f"SELECT COUNT(*) FROM word_occurrences WHERE s_id IN ({placeholders})",
            {k: v for k, v in binds.items() if k != "lim"},
        )
        total = cur.fetchone()[0] or 1
    data = [
        {"word": w, "count": c, "percentage": round(c * 100.0 / total, 2)} for w, c in rows
    ]
    lines = [f"{d['word']}: {d['count']} ({d['percentage']}%)" for d in data]
    summary = f"=== Most used words (top {limit}) ===\n" + "\n".join(lines)
    return {"text": summary, "data": data}


def get_words_by_length(conn, song_ids: list[int]) -> dict:
    ids = _resolve_ids(conn, song_ids)
    placeholders, binds = _in_binds(ids, "s")
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT LENGTH(w.word) AS len, w.word, COUNT(*) AS cnt
            FROM word_occurrences o JOIN words w ON w.w_id = o.w_id
            WHERE o.s_id IN ({placeholders})
            GROUP BY LENGTH(w.word), w.word
            ORDER BY len
            """,
            binds,
        )
        rows = cur.fetchall()
    by_len: dict[int, dict] = {}
    for length, word, cnt in rows:
        bucket = by_len.setdefault(length, {"length": length, "count": 0, "words": []})
        bucket["count"] += cnt
        bucket["words"].append(word)
    data = [by_len[k] for k in sorted(by_len)]
    lines = [f"{d['length']} chars: {d['count']} occurrence(s)" for d in data]
    summary = "=== Word appearances by length ===\n" + "\n".join(lines)
    return {"text": summary, "data": data}


def search_by_metadata(conn, search_string: str, limit: int) -> str:
    pattern = f"%{search_string.lower()}%"
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT title, artist, album, release_year FROM (
                SELECT title, artist, album, release_year
                FROM songs
                WHERE LOWER(title) LIKE :p OR LOWER(artist) LIKE :p
                   OR LOWER(album) LIKE :p OR TO_CHAR(release_year) LIKE :p
                ORDER BY title
            ) WHERE ROWNUM <= :lim
            """,
            {"p": pattern, "lim": limit},
        )
        rows = cur.fetchall()
    if not rows:
        return f'No songs matched "{search_string}".'
    lines = [
        f"{t} — {a or 'Unknown'} ({al or 'n/a'}, {y or 'n/a'})" for t, a, al, y in rows
    ]
    return f'=== Songs matching "{search_string}" ({len(rows)}) ===\n' + "\n".join(lines)


def show_full_song_lyrics(conn, song_ids: list[int]) -> dict:
    docs_meta: list[dict] = []
    ids = _resolve_ids(conn, song_ids)
    placeholders, binds = _in_binds(ids, "s")
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT s.title, l.content
            FROM songs s LEFT JOIN song_lyrics l ON l.s_id = s.s_id
            WHERE s.s_id IN ({placeholders})
            ORDER BY s.title
            """,
            binds,
        )
        for title, content in cur.fetchall():
            docs_meta.append(
                {
                    "songTitle": title,
                    "lineNumber": 1,
                    "before": [],
                    "match": [],
                    "after": [],
                    "content": content or "",
                }
            )
    summary = f"Showing full lyrics for {len(docs_meta)} song(s)."
    return {"text": summary, "data": docs_meta, "totalCount": len(docs_meta)}
