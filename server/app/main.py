"""FastAPI application exposing the concordance backend over HTTP.

The React front end calls these endpoints through thin TypeScript HTTP-client
services that preserve the original method signatures and return shapes.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import oracledb
from fastapi import FastAPI, File, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import concordance, config, db, repository, xml_io


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_pool()
    yield
    db.close_pool()


app = FastAPI(title="Concordance API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------
# Error handling: surface DB/validation errors as 400s with a clean message.
# --------------------------------------------------------------------------
@app.exception_handler(ValueError)
async def _value_error_handler(_request, exc: ValueError):
    from fastapi.responses import JSONResponse

    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(oracledb.DatabaseError)
async def _oracle_error_handler(_request, exc: oracledb.DatabaseError):
    from fastapi.responses import JSONResponse

    (err,) = exc.args
    message = getattr(err, "message", str(exc))
    return JSONResponse(status_code=400, content={"detail": message})


# --------------------------------------------------------------------------
# Request models
# --------------------------------------------------------------------------
class SongIn(BaseModel):
    title: str
    artist: str | None = None
    album: str | None = None
    release_year: int | None = None


class AddSongRequest(BaseModel):
    song: SongIn
    lyrics: str = ""


class SongIdsRequest(BaseModel):
    songIds: list[int] = []


class TextRequest(BaseModel):
    text: str


class NameRequest(BaseModel):
    name: str


class WordRequest(BaseModel):
    word: str


class WordSearchRequest(BaseModel):
    word: str
    songIds: list[int] = []
    limit: int = 100
    contextWords: int = 5


class PhraseSearchRequest(BaseModel):
    phraseId: int
    songIds: list[int] = []
    limit: int = 100
    contextWords: int = 5


class GroupSearchRequest(BaseModel):
    group: dict[str, Any]
    songIds: list[int] = []
    limit: int = 100
    contextWords: int = 5


class LimitRequest(BaseModel):
    songIds: list[int] = []
    limit: int = 100


class LocateRequest(BaseModel):
    indexStr: str
    songIds: list[int] = []
    indexMode: str = "word"
    contextWords: int = 5


class WordIndexRequest(BaseModel):
    word: str
    songIds: list[int] = []
    indexMode: str = "word"
    limit: int = 100


class MetadataRequest(BaseModel):
    searchString: str
    limit: int = 100


# --------------------------------------------------------------------------
# Health
# --------------------------------------------------------------------------
@app.get("/api/health")
def health() -> dict[str, bool]:
    return {"ready": True}


# --------------------------------------------------------------------------
# Songs
# --------------------------------------------------------------------------
@app.get("/api/songs")
def list_songs() -> list[dict[str, Any]]:
    return repository.get_songs()


@app.post("/api/songs", status_code=204)
def add_song(req: AddSongRequest) -> Response:
    repository.add_song(req.song.model_dump(), req.lyrics)
    return Response(status_code=204)


@app.delete("/api/songs/{song_id}", status_code=204)
def delete_song(song_id: int) -> Response:
    repository.delete_song(song_id)
    return Response(status_code=204)


@app.post("/api/lyrics")
def get_lyrics(req: SongIdsRequest) -> list[dict[str, Any]]:
    return repository.get_lyrics_for_songs(req.songIds)


# --------------------------------------------------------------------------
# Phrases
# --------------------------------------------------------------------------
@app.get("/api/phrases")
def list_phrases() -> list[dict[str, Any]]:
    return repository.get_phrases()


@app.post("/api/phrases", status_code=204)
def add_phrase(req: TextRequest) -> Response:
    repository.add_phrase(req.text)
    return Response(status_code=204)


@app.delete("/api/phrases/{phrase_id}", status_code=204)
def delete_phrase(phrase_id: int) -> Response:
    repository.delete_phrase(phrase_id)
    return Response(status_code=204)


# --------------------------------------------------------------------------
# Groups
# --------------------------------------------------------------------------
@app.get("/api/groups")
def list_groups() -> list[dict[str, Any]]:
    return repository.get_groups()


@app.post("/api/groups", status_code=204)
def add_group(req: NameRequest) -> Response:
    repository.add_group(req.name)
    return Response(status_code=204)


@app.delete("/api/groups/{group_id}", status_code=204)
def delete_group(group_id: int) -> Response:
    repository.delete_group(group_id)
    return Response(status_code=204)


@app.post("/api/groups/{group_id}/items", status_code=204)
def add_item(group_id: int, req: WordRequest) -> Response:
    repository.add_item_to_group(group_id, req.word)
    return Response(status_code=204)


@app.post("/api/groups/{group_id}/items/delete", status_code=204)
def delete_item(group_id: int, req: WordRequest) -> Response:
    repository.delete_item_from_group(group_id, req.word)
    return Response(status_code=204)


# --------------------------------------------------------------------------
# Concordance / queries / stats
# --------------------------------------------------------------------------
@app.post("/api/concordance/word")
def c_word(req: WordSearchRequest) -> dict[str, Any]:
    return concordance.find_word_occurrences(req.word, req.songIds, req.limit, req.contextWords)


@app.post("/api/concordance/phrase")
def c_phrase(req: PhraseSearchRequest) -> dict[str, Any]:
    phrases = repository.get_phrases()
    return concordance.find_phrase_occurrences(
        req.phraseId, req.songIds, phrases, req.limit, req.contextWords
    )


@app.post("/api/concordance/group")
def c_group(req: GroupSearchRequest) -> dict[str, Any]:
    return concordance.find_group_occurrences(req.group, req.songIds, req.limit, req.contextWords)


@app.post("/api/concordance/words-distinct")
def c_words_distinct(req: LimitRequest) -> dict[str, str]:
    return {"text": concordance.show_all_words_distinct(req.songIds, req.limit)}


@app.post("/api/concordance/words-index")
def c_words_index(req: LimitRequest) -> dict[str, str]:
    return {"text": concordance.show_all_words_index(req.songIds, req.limit)}


@app.post("/api/concordance/locate")
def c_locate(req: LocateRequest) -> dict[str, Any]:
    return concordance.locate_word_by_index(
        req.indexStr, req.songIds, req.indexMode, req.contextWords
    )


@app.post("/api/concordance/stats")
def c_stats(req: SongIdsRequest) -> dict[str, Any]:
    songs = repository.get_songs()
    return concordance.get_stats(req.songIds, songs)


@app.post("/api/concordance/word-frequency")
def c_word_freq(req: LimitRequest) -> dict[str, str]:
    return {"text": concordance.get_word_frequency(req.songIds, req.limit)}


@app.post("/api/concordance/most-used")
def c_most_used(req: LimitRequest) -> dict[str, Any]:
    return concordance.get_most_used_words(req.songIds, req.limit)


@app.post("/api/concordance/words-by-length")
def c_words_by_length(req: SongIdsRequest) -> dict[str, Any]:
    return concordance.get_words_by_length(req.songIds)


@app.post("/api/concordance/search-metadata")
def c_search_metadata(req: MetadataRequest) -> dict[str, str]:
    songs = repository.get_songs()
    return {"text": concordance.search_by_metadata(req.searchString, songs, req.limit)}


@app.post("/api/concordance/word-index")
def c_word_index(req: WordIndexRequest) -> dict[str, str]:
    return {"text": concordance.show_word_index(req.word, req.songIds, req.indexMode, req.limit)}


@app.post("/api/concordance/full-lyrics")
def c_full_lyrics(req: SongIdsRequest) -> dict[str, Any]:
    songs = repository.get_songs()
    return concordance.show_full_song_lyrics(req.songIds, songs)


# --------------------------------------------------------------------------
# Import / export (XML backup)
# --------------------------------------------------------------------------
@app.get("/api/export.xml")
def export_xml() -> Response:
    xml = xml_io.export_xml()
    return Response(
        content=xml,
        media_type="application/xml",
        headers={"Content-Disposition": 'attachment; filename="backup.xml"'},
    )


@app.post("/api/import", status_code=204)
async def import_xml(file: UploadFile = File(...)) -> Response:
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File could not be read as UTF-8 text.")
    xml_io.import_xml(text)
    return Response(status_code=204)
