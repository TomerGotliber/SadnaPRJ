
// --- Types ---
// Shared domain types used across the React UI and the HTTP client services.
// The data itself now lives in Oracle and is served by the Python FastAPI
// backend (see /server). These types mirror the JSON shapes that backend returns.

export type Song = {
  id: number;
  title: string;
  artist: string | null;
  album: string | null;
  release_year: number | null;
  word_count?: number;
};

export type Phrase = {
  id: number;
  text: string;
};

export type WordGroup = {
  id: number;
  name: string;
  items: string[];
}

export type WordOccurrence = {
  song_id: number;
  word_id: number;
  position: number;
  line_number: number;
  char_offset: number;
  word: string;
  title: string;
}

export type Lyric = {
  song_id: number;
  content: string;
}
