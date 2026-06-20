import type { Song, Phrase, WordGroup, Lyric } from '@/db/index';
import { apiGet, apiPost, apiDelete } from './http';

// Data access service.
//
// Previously this talked to an in-browser SQLite database; it is now a thin
// HTTP client over the Python FastAPI backend (Oracle). The method signatures
// and return shapes are unchanged, so the React UI is unaffected.
export class DataService {

  async init(): Promise<void> {
    // Verify the backend is reachable / its schema is ready.
    await apiGet<{ ready: boolean }>('/api/health');
    this._ready = true;
  }

  private _ready = false;

  isReady(): boolean {
    return this._ready;
  }

  async getSongs(): Promise<Song[]> {
    return apiGet<Song[]>('/api/songs');
  }

  async addSong(song: Omit<Song, 'id' | 'word_count'>, lyricContent: string): Promise<void> {
    await apiPost<void>('/api/songs', { song, lyrics: lyricContent });
  }

  async deleteSong(songId: number): Promise<void> {
    await apiDelete(`/api/songs/${songId}`);
  }

  async getLyricsForSongs(songIds: number[]): Promise<Lyric[]> {
    return apiPost<Lyric[]>('/api/lyrics', { songIds });
  }

  async getPhrases(): Promise<Phrase[]> {
    return apiGet<Phrase[]>('/api/phrases');
  }

  async addPhrase(phraseText: string): Promise<void> {
    await apiPost<void>('/api/phrases', { text: phraseText });
  }

  async deletePhrase(phraseId: number): Promise<void> {
    await apiDelete(`/api/phrases/${phraseId}`);
  }

  async getGroups(): Promise<WordGroup[]> {
    return apiGet<WordGroup[]>('/api/groups');
  }

  async addGroup(groupName: string): Promise<void> {
    await apiPost<void>('/api/groups', { name: groupName });
  }

  async deleteGroup(groupId: number): Promise<void> {
    await apiDelete(`/api/groups/${groupId}`);
  }

  async addWordToGroup(groupId: number, wordText: string): Promise<void> {
    await apiPost<void>(`/api/groups/${groupId}/items`, { word: wordText });
  }

  async removeWordFromGroup(groupId: number, wordText: string): Promise<void> {
    await apiPost<void>(`/api/groups/${groupId}/items/delete`, { word: wordText });
  }

  async importData(_data: any): Promise<void> {
    // Import is handled by the XML endpoint (see ImportExportService).
    throw new Error('Use ImportExportService.importDb to import data.');
  }

  async exportData(): Promise<any> {
    // Export is handled by the XML endpoint (see ImportExportService).
    throw new Error('Use ImportExportService.exportDb to export data.');
  }
}

export const dataService = new DataService();
