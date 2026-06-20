import { useMemo } from 'react';
import { dataService } from '@/backend/apis/data_apis';
import { concordanceService } from '@/backend/apis/query_apis';
import { importExportService } from '@/backend/apis/import_export_apis';
import { plotExportService } from '@/backend/apis/plot_export_apis';

export function useServices() {
  return useMemo(() => ({
    // Data service operations
    data: {
      init: () => dataService.init(),
      isReady: () => dataService.isReady(),
      getSongs: () => dataService.getSongs(),
      addSong: (song: Parameters<typeof dataService.addSong>[0], lyrics: string) => 
        dataService.addSong(song, lyrics),
      deleteSong: (id: number) => dataService.deleteSong(id),
      getLyricsForSongs: (songIds: number[]) => dataService.getLyricsForSongs(songIds),
      getPhrases: () => dataService.getPhrases(),
      addPhrase: (text: string) => dataService.addPhrase(text),
      deletePhrase: (id: number) => dataService.deletePhrase(id),
      getGroups: () => dataService.getGroups(),
      addGroup: (name: string) => dataService.addGroup(name),
      deleteGroup: (id: number) => dataService.deleteGroup(id),
      addWordToGroup: (groupId: number, wordText: string) => 
        dataService.addWordToGroup(groupId, wordText),
      removeWordFromGroup: (groupId: number, wordText: string) =>
        dataService.removeWordFromGroup(groupId, wordText),
    },

    // Concordance search and analysis operations
    concordance: {
      findWordOccurrences: (word: string, songIds: number[], limit: number, contextWords: number) =>
        concordanceService.findWordOccurrences(word, songIds, limit, contextWords),
      findPhraseOccurrences: (phraseId: number, songIds: number[], phrases: Parameters<typeof concordanceService.findPhraseOccurrences>[2], limit: number, contextWords: number) =>
        concordanceService.findPhraseOccurrences(phraseId, songIds, phrases, limit, contextWords),
      findGroupOccurrences: (group: Parameters<typeof concordanceService.findGroupOccurrences>[0], songIds: number[], limit: number, contextWords: number) =>
        concordanceService.findGroupOccurrences(group, songIds, limit, contextWords),
      showAllWordsDistinct: (songIds: number[], limit: number) =>
        concordanceService.showAllWordsDistinct(songIds, limit),
      showAllWordsIndex: (songIds: number[], limit: number) =>
        concordanceService.showAllWordsIndex(songIds, limit),
      locateWordByIndex: (indexStr: string, songIds: number[], indexMode: 'structural' | 'word', contextWords: number) =>
        concordanceService.locateWordByIndex(indexStr, songIds, indexMode, contextWords),
      getStats: (songIds: number[], songs: Parameters<typeof concordanceService.getStats>[1]) =>
        concordanceService.getStats(songIds, songs),
      getWordFrequency: (songIds: number[], limit: number) =>
        concordanceService.getWordFrequency(songIds, limit),
      getMostUsedWords: (songIds: number[], limit: number) =>
        concordanceService.getMostUsedWords(songIds, limit),
      getWordsByLength: (songIds: number[]) =>
        concordanceService.getWordsByLength(songIds),
      searchByMetadata: (searchString: string, songs: Parameters<typeof concordanceService.searchByMetadata>[1], limit: number) =>
        concordanceService.searchByMetadata(searchString, songs, limit),
      showWordIndex: (word: string, songIds: number[], indexMode: 'structural' | 'word', limit: number) =>
        concordanceService.showWordIndex(word, songIds, indexMode, limit),
      showFullSongLyrics: (songIds: number[], songs: Parameters<typeof concordanceService.showFullSongLyrics>[1]) =>
        concordanceService.showFullSongLyrics(songIds, songs),
    },

    // Import/export operations
    importExport: {
      exportDb: () => importExportService.exportDb(),
      importDb: (file: File) => importExportService.importDb(file),
    },

    // Plot export operations
    plotExport: {
      exportMostUsedWordsPlot: (data: Array<{word: string, count: number, percentage: number}>, title?: string) =>
        plotExportService.exportMostUsedWordsPlot(data, title),
      exportWordsByLengthPlot: (data: Array<{length: number, count: number, words: string[]}>, title?: string) =>
        plotExportService.exportWordsByLengthPlot(data, title),
      generateMostUsedWordsPlotDataURL: (data: Array<{word: string, count: number, percentage: number}>, title?: string) =>
        plotExportService.generateMostUsedWordsPlotDataURL(data, title),
      generateWordsByLengthPlotDataURL: (data: Array<{length: number, count: number, words: string[]}>, title?: string) =>
        plotExportService.generateWordsByLengthPlotDataURL(data, title),
      exportWordCountPlot: (data: Array<{song: string, count: number}>, title?: string) =>
        plotExportService.exportWordCountPlot(data, title),
      generateWordCountPlotDataURL: (data: Array<{song: string, count: number}>, title?: string) =>
        plotExportService.generateWordCountPlotDataURL(data, title),
    },
  }), []);
}

// Export individual services for direct access if needed
export { dataService, concordanceService, importExportService, plotExportService };
