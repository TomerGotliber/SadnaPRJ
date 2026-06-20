import type { Song, Phrase, WordGroup } from '@/db/index';
import { apiPost } from './http';

// Concordance / search / statistics service.
//
// Thin HTTP client over the Python FastAPI backend. All search, indexing and
// statistics logic now runs in Python against Oracle; this class only forwards
// requests and returns the JSON the backend produces. Method signatures and
// return shapes match the original in-browser implementation.

type Occurrence = {
  songTitle: string;
  lineNumber: number;
  verseNumber: number;
  wordPositionInSong: number;
  wordPositionInVerse: number;
  word: string;
  before: string[];
  match: string[];
  after: string[];
};

type OccurrenceResult = {
  text: string;
  data: Occurrence[];
  totalCount: number;
};

export class ConcordanceService {

  async findWordOccurrences(word: string, songIds: number[], limit: number, contextWords: number): Promise<OccurrenceResult> {
    return apiPost<OccurrenceResult>('/api/concordance/word', { word, songIds, limit, contextWords });
  }

  async findPhraseOccurrences(phraseId: number, songIds: number[], _phrases: Phrase[], limit: number, contextWords: number): Promise<OccurrenceResult> {
    // phrases are resolved server-side; the param is kept for signature compatibility.
    return apiPost<OccurrenceResult>('/api/concordance/phrase', { phraseId, songIds, limit, contextWords });
  }

  async findGroupOccurrences(group: WordGroup, songIds: number[], limit: number, contextWords: number): Promise<OccurrenceResult> {
    return apiPost<OccurrenceResult>('/api/concordance/group', { group, songIds, limit, contextWords });
  }

  async showAllWordsDistinct(songIds: number[], limit: number): Promise<string> {
    const res = await apiPost<{ text: string }>('/api/concordance/words-distinct', { songIds, limit });
    return res.text;
  }

  async showAllWordsIndex(songIds: number[], limit: number): Promise<string> {
    const res = await apiPost<{ text: string }>('/api/concordance/words-index', { songIds, limit });
    return res.text;
  }

  async locateWordByIndex(indexStr: string, songIds: number[], indexMode: 'structural' | 'word', contextWords: number): Promise<{
    text: string;
    data: any[];
    totalCount: number;
  }> {
    return apiPost('/api/concordance/locate', { indexStr, songIds, indexMode, contextWords });
  }

  async getStats(songIds: number[], _songs: Song[]): Promise<{ text: string; data: Array<{ song: string, count: number }> }> {
    return apiPost('/api/concordance/stats', { songIds });
  }

  async getWordFrequency(songIds: number[], limit: number): Promise<string> {
    const res = await apiPost<{ text: string }>('/api/concordance/word-frequency', { songIds, limit });
    return res.text;
  }

  async getMostUsedWords(songIds: number[], limit: number): Promise<{ text: string; data: Array<{ word: string, count: number, percentage: number }> }> {
    return apiPost('/api/concordance/most-used', { songIds, limit });
  }

  async getWordsByLength(songIds: number[]): Promise<{ text: string; data: Array<{ length: number, count: number, words: string[] }> }> {
    return apiPost('/api/concordance/words-by-length', { songIds });
  }

  async searchByMetadata(searchString: string, _songs: Song[], limit: number): Promise<string> {
    const res = await apiPost<{ text: string }>('/api/concordance/search-metadata', { searchString, limit });
    return res.text;
  }

  async showWordIndex(word: string, songIds: number[], indexMode: 'structural' | 'word', limit: number): Promise<string> {
    const res = await apiPost<{ text: string }>('/api/concordance/word-index', { word, songIds, indexMode, limit });
    return res.text;
  }

  async showFullSongLyrics(songIds: number[], _songs: Song[]): Promise<{
    text: string;
    data: Array<{
      songTitle: string;
      lineNumber: number;
      before: string[];
      match: string[];
      after: string[];
      content: string;
    }>;
    totalCount: number;
  }> {
    return apiPost('/api/concordance/full-lyrics', { songIds });
  }
}

export const concordanceService = new ConcordanceService();
