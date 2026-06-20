"""XML backup (export) and restore (import).

Export serialises the human-authored data (songs + lyrics, phrases, groups).
Import wipes the database and rebuilds it through the normal repository calls,
so words, word_occurrences and — importantly — phrase_occurrences are
regenerated and stay consistent (the teacher's invariant survives a restore).
"""

from xml.etree import ElementTree as ET

from . import models, repository


def export_xml(conn) -> str:
    root = ET.Element("concordance")

    phrases_el = ET.SubElement(root, "phrases")
    for phrase in repository.list_phrases(conn):
        ET.SubElement(phrases_el, "phrase", {"text": phrase["text"]})

    groups_el = ET.SubElement(root, "groups")
    for group in repository.list_groups(conn):
        g_el = ET.SubElement(groups_el, "group", {"name": group["name"]})
        for word in group["items"]:
            ET.SubElement(g_el, "word").text = word

    songs_el = ET.SubElement(root, "songs")
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT s.title, s.artist, s.album, s.release_year, l.content
            FROM songs s LEFT JOIN song_lyrics l ON l.s_id = s.s_id
            ORDER BY s.title
            """
        )
        for title, artist, album, year, content in cur.fetchall():
            attrs = {"title": title or ""}
            if artist:
                attrs["artist"] = artist
            if album:
                attrs["album"] = album
            if year is not None:
                attrs["year"] = str(year)
            s_el = ET.SubElement(songs_el, "song", attrs)
            ET.SubElement(s_el, "lyrics").text = content or ""

    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


def _wipe(conn) -> None:
    with conn.cursor() as cur:
        # ON DELETE CASCADE handles word_occurrences / members / occurrences.
        for table in ("phrase_occurrences", "word_group_members", "word_occurrences",
                      "song_lyrics", "songs", "phrases", "words", "word_groups"):
            cur.execute(f"DELETE FROM {table}")
    conn.commit()


def import_xml(conn, xml_bytes: bytes) -> dict:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML: {exc}") from exc

    _wipe(conn)

    # Phrases first, so that songs added afterwards populate phrase_occurrences.
    n_phrases = 0
    for phrase_el in root.findall("./phrases/phrase"):
        phrase_text = (phrase_el.get("text") or phrase_el.text or "").strip()
        if phrase_text:
            try:
                repository.add_phrase(conn, phrase_text)
                n_phrases += 1
            except ValueError:
                pass  # skip duplicates

    n_groups = 0
    for group_el in root.findall("./groups/group"):
        name = (group_el.get("name") or "").strip()
        if not name:
            continue
        try:
            g_id = repository.add_group(conn, name)
            n_groups += 1
        except ValueError:
            continue
        for word_el in group_el.findall("word"):
            if word_el.text and word_el.text.strip():
                repository.add_word_to_group(conn, g_id, word_el.text.strip())

    n_songs = 0
    for song_el in root.findall("./songs/song"):
        year_attr = song_el.get("year")
        song = models.SongInput(
            title=song_el.get("title") or "Untitled",
            artist=song_el.get("artist"),
            album=song_el.get("album"),
            release_year=int(year_attr) if year_attr and year_attr.isdigit() else None,
        )
        lyrics_el = song_el.find("lyrics")
        lyrics = lyrics_el.text if lyrics_el is not None and lyrics_el.text else ""
        try:
            repository.add_song(conn, song, lyrics)
            n_songs += 1
        except ValueError:
            pass  # skip duplicate songs

    return {"songs": n_songs, "phrases": n_phrases, "groups": n_groups}
