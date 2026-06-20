"""Pydantic request/response models.

Field names match the JSON the React frontend sends/expects (see
``src/backend/apis``), including its camelCase keys, so no aliasing is needed.
"""

from typing import Literal, Optional

from pydantic import BaseModel


# --- Data: songs / phrases / groups ----------------------------------------
class SongInput(BaseModel):
    title: str
    artist: Optional[str] = None
    album: Optional[str] = None
    release_year: Optional[int] = None


class AddSongRequest(BaseModel):
    song: SongInput
    lyrics: str = ""


class LyricsRequest(BaseModel):
    songIds: list[int]


class PhraseRequest(BaseModel):
    text: str


class GroupRequest(BaseModel):
    name: str


class GroupItemRequest(BaseModel):
    word: str


class WordGroup(BaseModel):
    id: int
    name: str
    items: list[str] = []


# --- Concordance / search --------------------------------------------------
IndexMode = Literal["structural", "word"]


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
    group: WordGroup
    songIds: list[int] = []
    limit: int = 100
    contextWords: int = 5


class SongIdsLimitRequest(BaseModel):
    songIds: list[int] = []
    limit: int = 100


class SongIdsRequest(BaseModel):
    songIds: list[int] = []


class LocateRequest(BaseModel):
    indexStr: str
    songIds: list[int] = []
    indexMode: IndexMode = "structural"
    contextWords: int = 5


class WordIndexRequest(BaseModel):
    word: str
    songIds: list[int] = []
    indexMode: IndexMode = "structural"
    limit: int = 100


class SearchMetadataRequest(BaseModel):
    searchString: str
    limit: int = 100
