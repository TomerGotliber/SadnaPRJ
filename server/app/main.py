"""FastAPI application exposing the concordance HTTP API.

The endpoint paths and JSON shapes match exactly what the React frontend
expects (see ``src/backend/apis/*.ts``).
"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from . import concordance, config, db, models, repository, schema, xml_io


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_pool()
    with db.get_conn() as conn:
        schema.ensure_schema(conn)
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


def conn_dep():
    yield from db.db_conn()


# --- Health -----------------------------------------------------------------
@app.get("/api/health")
def health():
    return {"ready": True}


# --- Songs ------------------------------------------------------------------
@app.get("/api/songs")
def get_songs(conn=Depends(conn_dep)):
    return repository.list_songs(conn)


@app.post("/api/songs", status_code=201)
def add_song(req: models.AddSongRequest, conn=Depends(conn_dep)):
    try:
        repository.add_song(conn, req.song, req.lyrics)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"ok": True}


@app.delete("/api/songs/{song_id}", status_code=204)
def delete_song(song_id: int, conn=Depends(conn_dep)):
    repository.delete_song(conn, song_id)
    return Response(status_code=204)


@app.post("/api/lyrics")
def get_lyrics(req: models.LyricsRequest, conn=Depends(conn_dep)):
    return repository.get_lyrics(conn, req.songIds)


# --- Phrases ----------------------------------------------------------------
@app.get("/api/phrases")
def get_phrases(conn=Depends(conn_dep)):
    return repository.list_phrases(conn)


@app.post("/api/phrases", status_code=201)
def add_phrase(req: models.PhraseRequest, conn=Depends(conn_dep)):
    try:
        repository.add_phrase(conn, req.text)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"ok": True}


@app.delete("/api/phrases/{phrase_id}", status_code=204)
def delete_phrase(phrase_id: int, conn=Depends(conn_dep)):
    repository.delete_phrase(conn, phrase_id)
    return Response(status_code=204)


# --- Groups -----------------------------------------------------------------
@app.get("/api/groups")
def get_groups(conn=Depends(conn_dep)):
    return repository.list_groups(conn)


@app.post("/api/groups", status_code=201)
def add_group(req: models.GroupRequest, conn=Depends(conn_dep)):
    try:
        repository.add_group(conn, req.name)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"ok": True}


@app.delete("/api/groups/{group_id}", status_code=204)
def delete_group(group_id: int, conn=Depends(conn_dep)):
    repository.delete_group(conn, group_id)
    return Response(status_code=204)


@app.post("/api/groups/{group_id}/items", status_code=201)
def add_group_item(group_id: int, req: models.GroupItemRequest, conn=Depends(conn_dep)):
    repository.add_word_to_group(conn, group_id, req.word)
    return {"ok": True}


@app.post("/api/groups/{group_id}/items/delete")
def remove_group_item(group_id: int, req: models.GroupItemRequest, conn=Depends(conn_dep)):
    repository.remove_word_from_group(conn, group_id, req.word)
    return {"ok": True}


# --- Concordance: search ----------------------------------------------------
@app.post("/api/concordance/word")
def concordance_word(req: models.WordSearchRequest, conn=Depends(conn_dep)):
    return concordance.find_word_occurrences(conn, req.word, req.songIds, req.limit, req.contextWords)


@app.post("/api/concordance/phrase")
def concordance_phrase(req: models.PhraseSearchRequest, conn=Depends(conn_dep)):
    return concordance.find_phrase_occurrences(conn, req.phraseId, req.songIds, req.limit, req.contextWords)


@app.post("/api/concordance/group")
def concordance_group(req: models.GroupSearchRequest, conn=Depends(conn_dep)):
    return concordance.find_group_occurrences(conn, req.group.items, req.songIds, req.limit, req.contextWords)


# --- Concordance: dictionary / index ---------------------------------------
@app.post("/api/concordance/words-distinct")
def words_distinct(req: models.SongIdsLimitRequest, conn=Depends(conn_dep)):
    return {"text": concordance.show_all_words_distinct(conn, req.songIds, req.limit)}


@app.post("/api/concordance/words-index")
def words_index(req: models.SongIdsLimitRequest, conn=Depends(conn_dep)):
    return {"text": concordance.show_all_words_index(conn, req.songIds, req.limit)}


@app.post("/api/concordance/word-index")
def word_index(req: models.WordIndexRequest, conn=Depends(conn_dep)):
    return {"text": concordance.show_word_index(conn, req.word, req.songIds, req.indexMode, req.limit)}


@app.post("/api/concordance/locate")
def locate(req: models.LocateRequest, conn=Depends(conn_dep)):
    return concordance.locate_word_by_index(conn, req.indexStr, req.songIds, req.indexMode, req.contextWords)


# --- Concordance: statistics ------------------------------------------------
@app.post("/api/concordance/stats")
def stats(req: models.SongIdsRequest, conn=Depends(conn_dep)):
    return concordance.get_stats(conn, req.songIds)


@app.post("/api/concordance/word-frequency")
def word_frequency(req: models.SongIdsLimitRequest, conn=Depends(conn_dep)):
    return {"text": concordance.get_word_frequency(conn, req.songIds, req.limit)}


@app.post("/api/concordance/most-used")
def most_used(req: models.SongIdsLimitRequest, conn=Depends(conn_dep)):
    return concordance.get_most_used_words(conn, req.songIds, req.limit)


@app.post("/api/concordance/words-by-length")
def words_by_length(req: models.SongIdsRequest, conn=Depends(conn_dep)):
    return concordance.get_words_by_length(conn, req.songIds)


@app.post("/api/concordance/search-metadata")
def search_metadata(req: models.SearchMetadataRequest, conn=Depends(conn_dep)):
    return {"text": concordance.search_by_metadata(conn, req.searchString, req.limit)}


@app.post("/api/concordance/full-lyrics")
def full_lyrics(req: models.SongIdsRequest, conn=Depends(conn_dep)):
    return concordance.show_full_song_lyrics(conn, req.songIds)


# --- Backup / restore -------------------------------------------------------
@app.get("/api/export.xml")
def export_xml(conn=Depends(conn_dep)):
    xml = xml_io.export_xml(conn)
    return PlainTextResponse(xml, media_type="application/xml")


@app.post("/api/import")
async def import_xml(file: UploadFile, conn=Depends(conn_dep)):
    content = await file.read()
    try:
        result = xml_io.import_xml(conn, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"ok": True, "imported": result}
