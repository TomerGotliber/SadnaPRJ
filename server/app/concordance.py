"""Concordance search, indexing and statistics.

Python port of ``query_apis.ts``. Each function returns the same
``{text, data, totalCount}`` (or plain string) shapes the React UI consumes,
so the front end is unchanged.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from . import repository

_PHRASE_SPLIT = re.compile(r"[\s.,!?;:\"'()\[\]{}]+")


def find_word_occurrences(
    word: str, song_ids: list[int], limit: int, context_words: int
) -> dict[str, Any]:
    if not word.strip():
        return {"text": "Please enter a word to search for.", "data": [], "totalCount": 0}
    if not song_ids:
        return {"text": "Please select at least one song.", "data": [], "totalCount": 0}

    matches = repository.search_word_positions(word, song_ids)
    if not matches:
        return {"text": f'No occurrences of word "{word}" found.', "data": [], "totalCount": 0}

    occurrences: list[dict[str, Any]] = []
    for match in matches[:limit]:
        context = repository.get_word_context(match["song_id"], match["position"], context_words)
        if context:
            occurrences.append(
                {
                    "songTitle": match["song_title"],
                    "lineNumber": context["line_number"],
                    "verseNumber": context["paragraph_number"],
                    "wordPositionInSong": context["word_position_in_song"],
                    "wordPositionInVerse": context["word_position_in_verse"],
                    "word": word,
                    "before": context["before"],
                    "match": context["match"],
                    "after": context["after"],
                }
            )
    return {
        "text": f'Found {len(matches)} occurrences of word "{word}"',
        "data": occurrences,
        "totalCount": len(matches),
    }


def find_phrase_occurrences(
    phrase_id: int, song_ids: list[int], phrases: list[dict[str, Any]], limit: int, context_words: int
) -> dict[str, Any]:
    phrase = next((p for p in phrases if p["id"] == phrase_id), None)
    if phrase is None:
        return {"text": "Phrase not found.", "data": [], "totalCount": 0}

    phrase_matches = repository.search_phrase_occurrences(phrase_id, song_ids)
    if not phrase_matches:
        return {
            "text": f'No occurrences of phrase "{phrase["text"]}" found.',
            "data": [],
            "totalCount": 0,
        }

    phrase_words = [w for w in _PHRASE_SPLIT.split(phrase["text"]) if w]
    occurrences: list[dict[str, Any]] = []
    for match in phrase_matches[:limit]:
        context = repository.get_phrase_context(
            match["song_id"], match["position"], len(phrase_words), context_words
        )
        if context:
            occurrences.append(
                {
                    "songTitle": match["song_title"],
                    "lineNumber": context["line_number"],
                    "verseNumber": context["paragraph_number"],
                    "wordPositionInSong": context["word_position_in_song"],
                    "wordPositionInVerse": context["word_position_in_verse"],
                    "word": phrase["text"],
                    "before": context["before"],
                    "match": context["match"],
                    "after": context["after"],
                }
            )
    return {
        "text": f'Found {len(phrase_matches)} occurrences of phrase "{phrase["text"]}"',
        "data": occurrences,
        "totalCount": len(phrase_matches),
    }


def find_group_occurrences(
    group: dict[str, Any], song_ids: list[int], limit: int, context_words: int
) -> dict[str, Any]:
    all_occurrences: list[dict[str, Any]] = []
    total_found = 0
    for word in group.get("items", []):
        word_results = find_word_occurrences(word.lower(), song_ids, limit, context_words)
        if word_results["data"]:
            for occ in word_results["data"]:
                all_occurrences.append(
                    {
                        "songTitle": occ["songTitle"],
                        "lineNumber": occ["lineNumber"],
                        "verseNumber": occ["verseNumber"],
                        "wordPositionInSong": occ["wordPositionInSong"],
                        "wordPositionInVerse": occ["wordPositionInVerse"],
                        "before": occ["before"],
                        "match": occ["match"],
                        "after": occ["after"],
                        "word": word,
                    }
                )
            total_found += word_results["totalCount"]

    if not all_occurrences:
        return {
            "text": f'No occurrences found for any words in group "{group["name"]}".',
            "data": [],
            "totalCount": 0,
        }
    return {
        "text": f'Found {total_found} occurrences for group "{group["name"]}"',
        "data": all_occurrences,
        "totalCount": total_found,
    }


def show_all_words_distinct(song_ids: list[int], limit: int) -> str:
    words = repository.get_full_word_list(song_ids)
    distinct: list[str] = list(dict.fromkeys(w["word"] for w in words))
    return (
        f"Total distinct words: {len(distinct)}\n\n"
        + ", ".join(distinct[:limit])
    )


def show_all_words_index(song_ids: list[int], limit: int) -> str:
    words = repository.get_full_word_list_by_song(song_ids)
    if not words:
        return "No words found in selected songs."

    result = f"Total words: {len(words)}\n\n"
    current_song_id = -1
    song_word_index = 1
    word_count = 0
    for w in words:
        if word_count >= limit:
            break
        if w["song_id"] != current_song_id:
            if current_song_id != -1:
                result += "\n"
            result += f"=== {w['song_title']} ===\n"
            current_song_id = w["song_id"]
            song_word_index = 1
        result += f"{song_word_index}: {w['word']}\n"
        song_word_index += 1
        word_count += 1
    return result


def locate_word_by_index(
    index_str: str, song_ids: list[int], index_mode: str, context_words: int
) -> dict[str, Any]:
    if index_mode == "structural":
        parts = index_str.split(",")
        if len(parts) != 3:
            return {
                "text": "Please enter paragraph, line, and word position numbers.",
                "data": [],
                "totalCount": 0,
            }
        try:
            paragraph_num, relative_line_num, word_pos_in_line = (int(p) for p in parts)
        except ValueError:
            return {
                "text": "Please enter valid positive numbers for paragraph, line, and word position.",
                "data": [],
                "totalCount": 0,
            }
        if any(v <= 0 for v in (paragraph_num, relative_line_num, word_pos_in_line)):
            return {
                "text": "Please enter valid positive numbers for paragraph, line, and word position.",
                "data": [],
                "totalCount": 0,
            }
        if not song_ids:
            return {"text": "Please select at least one song.", "data": [], "totalCount": 0}

        rows = repository.locate_word_by_relative_index(
            song_ids, paragraph_num, relative_line_num, word_pos_in_line
        )
        results: list[dict[str, Any]] = []
        song_info: list[str] = []
        for row in rows:
            context = repository.get_word_context(row["song_id"], row["position"], context_words)
            if context:
                results.append(
                    {
                        "songTitle": row["song_title"],
                        "lineNumber": context["line_number"],
                        "verseNumber": context["paragraph_number"],
                        "wordPositionInSong": context["word_position_in_song"],
                        "wordPositionInVerse": context["word_position_in_verse"],
                        "word": row["word"],
                        "before": context["before"],
                        "match": context["match"],
                        "after": context["after"],
                        "position": row["position"],
                        "songPosition": context["word_position_in_song"],
                        "paragraphNumber": context["paragraph_number"],
                    }
                )
                song_info.append(
                    f'{row["song_title"]}: "{row["word"]}" '
                    f"(P{paragraph_num}, L{relative_line_num}, W{word_pos_in_line})"
                )
        if not results:
            return {
                "text": (
                    f"No word found at paragraph {paragraph_num}, line {relative_line_num}, "
                    f"word position {word_pos_in_line} in any selected song."
                ),
                "data": [],
                "totalCount": 0,
            }
        return {
            "text": (
                f"Word at paragraph {paragraph_num}, line {relative_line_num}, "
                f"position {word_pos_in_line} (found in {len(results)} of {len(song_ids)} songs)\n"
                + ", ".join(song_info)
            ),
            "data": results,
            "totalCount": len(results),
        }

    # index_mode == "word"
    try:
        index = int(index_str)
    except ValueError:
        return {
            "text": "Please enter a valid positive number for the word position.",
            "data": [],
            "totalCount": 0,
        }
    if index <= 0:
        return {
            "text": "Please enter a valid positive number for the word position.",
            "data": [],
            "totalCount": 0,
        }
    if not song_ids:
        return {"text": "Please select at least one song.", "data": [], "totalCount": 0}

    rows = repository.locate_word_by_absolute_position_in_song(song_ids, index)
    results = []
    song_info = []
    for r in rows:
        context = repository.get_word_context(r["song_id"], r["position"], context_words)
        if context:
            results.append(
                {
                    "songTitle": r["song_title"],
                    "lineNumber": context["line_number"],
                    "verseNumber": context["paragraph_number"],
                    "wordPositionInSong": context["word_position_in_song"],
                    "wordPositionInVerse": context["word_position_in_verse"],
                    "word": r["word"],
                    "before": context["before"],
                    "match": context["match"],
                    "after": context["after"],
                    "position": r["position"],
                    "songPosition": context["word_position_in_song"],
                    "paragraphNumber": r["paragraph_number"],
                }
            )
            song_info.append(
                f'{r["song_title"]}: "{r["word"]}" (position {context["word_position_in_song"]})'
            )
    if not results:
        return {
            "text": f"No word found at position {index} in any selected song.",
            "data": [],
            "totalCount": 0,
        }
    return {
        "text": (
            f"Words at position {index} (found in {len(results)} of {len(song_ids)} songs)\n"
            + ", ".join(song_info)
        ),
        "data": results,
        "totalCount": len(results),
    }


def show_full_song_lyrics(song_ids: list[int], songs: list[dict[str, Any]]) -> dict[str, Any]:
    if not song_ids:
        return {"text": "Please select at least one song.", "data": [], "totalCount": 0}

    selected = [s for s in songs if s["id"] in song_ids]
    all_lyrics = repository.get_lyrics_for_songs(song_ids)
    lyrics_map = {l["song_id"]: l["content"] for l in all_lyrics}
    data = [
        {
            "songTitle": song["title"],
            "lineNumber": 1,
            "before": [],
            "match": [],
            "after": [],
            "content": lyrics_map.get(song["id"], ""),
        }
        for song in selected
    ]
    plural = "" if len(selected) == 1 else "s"
    return {
        "text": f"Showing lyrics for {len(selected)} song{plural}",
        "data": data,
        "totalCount": len(selected),
    }


def get_stats(song_ids: list[int], songs: list[dict[str, Any]]) -> dict[str, Any]:
    selected = [s for s in songs if s["id"] in song_ids]
    total_words = 0
    song_data: list[dict[str, Any]] = []
    for song in selected:
        count = song.get("word_count") or 0
        total_words += count
        song_data.append({"song": song["title"], "count": count})
    song_data.sort(key=lambda x: x["count"], reverse=True)
    text = (
        "Word Count Statistics:\n\n"
        f"Total words (all selected songs): {total_words}\n\n"
        + "\n".join(f"{item['song']}: {item['count']} words" for item in song_data)
    )
    return {"text": text, "data": song_data}


def _frequency(song_ids: list[int]) -> tuple[dict[str, int], int]:
    words = repository.get_full_word_list(song_ids)
    freq: dict[str, int] = defaultdict(int)
    for item in words:
        freq[item["word"]] += 1
    return freq, len(words)


def get_word_frequency(song_ids: list[int], limit: int) -> str:
    freq, _ = _frequency(song_ids)
    ordered = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
    return (
        f"Word Frequency (Top {limit}):\n\n"
        + "\n".join(f"{word}: {count}" for word, count in ordered[:limit])
    )


def get_most_used_words(song_ids: list[int], limit: int) -> dict[str, Any]:
    freq, total = _frequency(song_ids)
    ordered = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:limit]
    data = [
        {
            "word": word,
            "count": count,
            "percentage": (count / total * 100) if total else 0,
        }
        for word, count in ordered
    ]
    text = f"Most Used Words (Top {limit}):\n\n" + "\n".join(
        f"{item['word']}: {item['count']} occurrences ({item['percentage']:.2f}%)"
        for item in data
    )
    return {"text": text, "data": data}


def get_words_by_length(song_ids: list[int]) -> dict[str, Any]:
    freq, _ = _frequency(song_ids)
    length_groups: dict[int, dict[str, Any]] = {}
    for word, count in freq.items():
        length = len(word)
        grp = length_groups.setdefault(length, {"count": 0, "words": []})
        grp["count"] += count
        grp["words"].append(f"{word} ({count})")

    def _count_in(label: str) -> int:
        try:
            return int(label.split("(")[1].split(")")[0])
        except (IndexError, ValueError):
            return 0

    data = []
    for length in sorted(length_groups):
        grp = length_groups[length]
        words_sorted = sorted(grp["words"], key=_count_in, reverse=True)
        data.append({"length": length, "count": grp["count"], "words": words_sorted})

    blocks = []
    for item in data:
        top_words = item["words"][:8]
        remaining = len(item["words"]) - 8
        block = (
            f"═══ Length {item['length']} ═══\n"
            f"Total occurrences: {item['count']}\n"
            f"Unique words: {len(item['words'])}\n"
            "Top words:\n"
            + "\n".join(f"  • {w}" for w in top_words)
            + (f"\n  ... and {remaining} more" if remaining > 0 else "")
        )
        blocks.append(block)
    text = "Word Appearances by Length:\n\n" + "\n\n".join(blocks)
    return {"text": text, "data": data}


def search_by_metadata(search_string: str, songs: list[dict[str, Any]], limit: int) -> str:
    if not search_string.strip():
        return "Please enter a string to search for in metadata."
    search_lower = search_string.lower()
    try:
        search_as_number = int(search_string)
    except ValueError:
        search_as_number = None

    def matches(song: dict[str, Any]) -> bool:
        return (
            search_lower in (song.get("title") or "").lower()
            or search_lower in (song.get("artist") or "").lower()
            or search_lower in (song.get("album") or "").lower()
            or (song.get("release_year") is not None and song["release_year"] == search_as_number)
        )

    matching = [s for s in songs if matches(s)]
    if not matching:
        return f'No songs found matching "{search_string}".'
    return (
        f'Found {len(matching)} songs matching "{search_string}":\n\n'
        + "\n".join(
            f"Title: {s['title']}\nArtist: {s.get('artist') or 'N/A'}\n"
            f"Album: {s.get('album') or 'N/A'}\nYear: {s.get('release_year') or 'N/A'}\n---"
            for s in matching[:limit]
        )
    )


def show_word_index(word: str, song_ids: list[int], index_mode: str, limit: int) -> str:
    if not word.strip():
        return "Please enter a word to show in index."
    if not song_ids:
        return "Please select at least one song."

    if index_mode == "structural":
        rows = repository.get_word_index_structural(word, song_ids)
        if not rows:
            return f'No occurrences of word "{word}" found in selected songs.'

        song_groups: dict[int, dict[str, Any]] = {}
        for r in rows:
            sg = song_groups.setdefault(
                r["song_id"], {"title": r["song_title"], "paragraphs": {}}
            )
            para = sg["paragraphs"].setdefault(r["paragraph_number"], {"lines": {}})
            para["lines"].setdefault(r["relative_line"], []).append(r["word_pos_in_line"])

        result = f'Structural index for word "{word}" ({len(rows)} total occurrences):\n\n'
        for group in list(song_groups.values())[:limit]:
            result += f"=== {group['title']} ===\n"
            for paragraph_num, paragraph in group["paragraphs"].items():
                result += f"  Paragraph {paragraph_num}:\n"
                for relative_line, positions in paragraph["lines"].items():
                    result += f"    Line {relative_line}: word {', '.join(map(str, positions))}\n"
            result += "\n"
        return result

    matches = repository.search_word_positions(word, song_ids)
    if not matches:
        return f'No occurrences of word "{word}" found in selected songs.'
    song_groups = {}
    for m in matches:
        ctx = repository.get_word_context(m["song_id"], m["position"], 0)
        if not ctx:
            continue
        sg = song_groups.setdefault(m["song_id"], {"title": m["song_title"], "relPositions": []})
        sg["relPositions"].append(ctx["word_position_in_song"])
    result = f'Word index for word "{word}" ({len(matches)} total occurrences):\n\n'
    for group in list(song_groups.values())[:limit]:
        rel = sorted(group["relPositions"])
        result += f"=== {group['title']} ===\n"
        result += f"  Positions: {', '.join(map(str, rel))}\n\n"
    return result
