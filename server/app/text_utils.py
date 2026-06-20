"""Tokenization helpers.

These mirror the original TypeScript implementation exactly so that word
indexing and phrase matching produce identical results to the previous app.
"""
from __future__ import annotations

import re

# Strip these punctuation characters from the start/end of a token.
# Mirrors the JS regex: /^[.,!?;:"()\[\]{}]+|[.,!?;:"()\[\]{}]+$/g
_EDGE_PUNCT = re.compile(r'^[.,!?;:"()\[\]{}]+|[.,!?;:"()\[\]{}]+$')
_WHITESPACE = re.compile(r"\s+")


def strip_edges(word: str) -> str:
    return _EDGE_PUNCT.sub("", word)


def split_line(line: str) -> list[str]:
    """Split a line into raw (punctuation-stripped, NOT lowercased) tokens."""
    return [
        stripped
        for raw in _WHITESPACE.split(line)
        if raw
        for stripped in (strip_edges(raw),)
        if stripped
    ]


def tokenize_text(text: str) -> list[str]:
    """Tokenize free text into stripped tokens (used for phrase matching)."""
    return [
        stripped
        for raw in _WHITESPACE.split(text)
        if raw
        for stripped in (strip_edges(raw),)
        if stripped
    ]
