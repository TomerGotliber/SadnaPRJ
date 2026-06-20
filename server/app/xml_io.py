"""XML backup import/export.

Python port of ``import_export_apis.ts``. Produces and consumes the exact same
``<backup>`` structure as the original app (see backup.xml), so existing
backups remain compatible in both directions.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

from . import repository


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------
def _escape(value: Any) -> str:
    s = str(value)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("'", "&apos;")
        .replace('"', "&quot;")
    )


def _singular(name: str) -> str:
    # Mirrors the TS serializer: drop a trailing "s", else append "Item".
    return name[:-1] if name.endswith("s") else name + "Item"


def _serialize_node(out: list[str], node: Any, name: str, indent: str) -> None:
    if isinstance(node, list):
        out.append(f"{indent}<{name}>\n")
        child = _singular(name)
        for item in node:
            _serialize_node(out, item, child, indent + "  ")
        out.append(f"{indent}</{name}>\n")
    elif isinstance(node, dict):
        out.append(f"{indent}<{name}>\n")
        for key, value in node.items():
            if key == "items" and isinstance(value, list):
                for item in value:
                    out.append(f"{indent}  <item>{_escape(item)}</item>\n")
            else:
                _serialize_node(out, value, key, indent + "  ")
        out.append(f"{indent}</{name}>\n")
    else:
        # None becomes an empty element, matching String(null) -> "null"? The TS
        # used String(node); for null fields the original wrote "null". We keep
        # empty text for None so re-import treats it as null.
        text = "" if node is None else _escape(node)
        out.append(f"{indent}<{name}>{text}</{name}>\n")


def export_xml() -> str:
    data = repository.export_data()
    out: list[str] = ['<?xml version="1.0" encoding="UTF-8"?>\n<backup>\n']
    for key, value in data.items():
        _serialize_node(out, value, key, "  ")
    out.append("</backup>")
    return "".join(out)


# --------------------------------------------------------------------------
# Import
# --------------------------------------------------------------------------
def _text(elem: ET.Element, tag: str) -> str | None:
    child = elem.find(tag)
    if child is None or child.text is None:
        return None
    return child.text


def _int(elem: ET.Element, tag: str) -> int | None:
    text = _text(elem, tag)
    if text is None or text.strip() == "" or text.strip().lower() == "null":
        return None
    try:
        return int(text)
    except ValueError:
        return None


def import_xml(xml_string: str) -> None:
    root = ET.fromstring(xml_string)

    data: dict[str, Any] = {
        "songs": [],
        "phrases": [],
        "wordGroups": [],
        "words": [],
        "wordOccurrences": [],
        "phraseOccurrences": [],
    }

    for el in root.iter("song"):
        sid = _int(el, "id")
        if sid is None:
            continue
        data["songs"].append(
            {
                "id": sid,
                "title": _text(el, "title"),
                "artist": _text(el, "artist"),
                "album": _text(el, "album"),
                "release_year": _int(el, "release_year"),
            }
        )

    for el in root.iter("phrase"):
        pid = _int(el, "id")
        if pid is None:
            continue
        data["phrases"].append({"id": pid, "text": _text(el, "text")})

    for el in root.iter("wordGroup"):
        gid = _int(el, "id")
        if gid is None:
            continue
        items = [item.text for item in el.iter("item") if item.text]
        data["wordGroups"].append({"id": gid, "name": _text(el, "name"), "items": items})

    for el in root.iter("word"):
        wid = _int(el, "id")
        word = _text(el, "word")
        if wid is not None and word is not None:
            data["words"].append({"id": wid, "word": word})

    for el in root.iter("wordOccurrence"):
        song_id = _int(el, "song_id")
        word_id = _int(el, "word_id")
        position = _int(el, "position")
        if song_id is None or word_id is None or position is None:
            continue
        data["wordOccurrences"].append(
            {
                "song_id": song_id,
                "word_id": word_id,
                "position": position,
                "line_number": _int(el, "line_number"),
                "char_offset": _int(el, "char_offset"),
                "paragraph_number": _int(el, "paragraph_number"),
            }
        )

    for el in root.iter("phraseOccurrence"):
        song_id = _int(el, "song_id")
        phrase_id = _int(el, "phrase_id")
        position = _int(el, "position")
        if song_id is None or phrase_id is None or position is None:
            continue
        data["phraseOccurrences"].append(
            {"song_id": song_id, "phrase_id": phrase_id, "position": position}
        )

    repository.import_data(data)
