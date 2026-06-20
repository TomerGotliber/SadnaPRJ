
"use client";

import { useState, useRef, ChangeEvent, useEffect } from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Trash2, Upload, FileUp, FileDown, PlusCircle, Loader2 } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
  DialogClose,
} from '@/components/ui/dialog';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { useToast } from "@/hooks/up-popups";
import { type Song, type Phrase, type WordGroup } from '@/db/index';
import { useServices } from '@/hooks/use-services';


export default function ConcordationSystemPage() {
  const [dbReady, setDbReady] = useState(false);
  const [songs, setSongs] = useState<Song[]>([]);
  const [checkedSongs, setCheckedSongs] = useState<Record<number, boolean>>({});
  const [phrases, setPhrases] = useState<Phrase[]>([]);
  const [groups, setGroups] = useState<WordGroup[]>([]);
  const [isAddSongOpen, setIsAddSongOpen] = useState(false);
  
  const [newSongTitle, setNewSongTitle] = useState('');
  const [newSongArtist, setNewSongArtist] = useState('');
  const [newSongAlbum, setNewSongAlbum] = useState('');
  const [newSongYear, setNewSongYear] = useState('');
  const [newSongLyrics, setNewSongLyrics] = useState('');

  const [newPhrase, setNewPhrase] = useState('');
  const [newGroupName, setNewGroupName] = useState('');
  const [newItemText, setNewItemText] = useState('');
  
  const dbImportInputRef = useRef<HTMLInputElement>(null);
  const addSongFileInputRef = useRef<HTMLInputElement>(null);
  const { toast } = useToast();
  const services = useServices();

  const [queryType, setQueryType] = useState('find-occurrences');
  const [searchType, setSearchType] = useState('by-word');
  const [searchString, setSearchString] = useState('');
  const [selectedPhraseId, setSelectedPhraseId] = useState('');
  const [selectedGroupId, setSelectedGroupId] = useState('');
  const [limit, setLimit] = useState(10);
  const [contextWords, setContextWords] = useState(5);
  const [indexMode, setIndexMode] = useState('word'); // 'structural' or 'word'
  const [paragraphNumber, setParagraphNumber] = useState('1');
  const [lineNumber, setLineNumber] = useState('1');
  const [wordPositionInLine, setWordPositionInLine] = useState('1');
  const [results, setResults] = useState('');
  const [selectedText, setSelectedText] = useState('');
  const [showAddPhraseButton, setShowAddPhraseButton] = useState(false);
  const [currentStatData, setCurrentStatData] = useState<{
    type: 'most-used' | 'word-length' | 'word-count';
    data: any;
  } | null>(null);
  const [currentPlotDataURL, setCurrentPlotDataURL] = useState<string | null>(null);
  const [showFullLyricsModal, setShowFullLyricsModal] = useState(false);
  const [fullLyricsData, setFullLyricsData] = useState<{
    title: string;
    lyrics: string;
    searchTerm?: string;
  } | null>(null);
  const [currentOccurrenceData, setCurrentOccurrenceData] = useState<{
    data: Array<{
      songTitle: string;
      lineNumber: number;
      verseNumber?: number;
      wordPositionInSong?: number;
      wordPositionInVerse?: number;
      before: string[];
      match: string[];
      after: string[];
      word?: string;
      content?: string; // For full lyrics display
      position?: number;
      songPosition?: number;
      paragraphNumber?: number;
    }>;
    totalCount: number;
    currentIndex: number;
  } | null>(null);

  // --- Database Initialization and Data Loading ---
  useEffect(() => {
    const initDb = async () => {
      try {
        await services.data.init();
        await loadAllData();
                
        setDbReady(true);
      } catch (error) {
        console.error("Failed to initialize database:", error);
        toast({
          title: "Database Error",
          description: "Could not initialize the local database. Please try refreshing the page.",
          variant: "destructive",
        });
      }
    };
    initDb();
  }, [toast]);

  const loadAllData = async () => {
    if (!services.data.isReady()) return;
    setSongs(await services.data.getSongs());
    setPhrases(await services.data.getPhrases());
    setGroups(await services.data.getGroups());
  };


  // --- Helper Functions ---
  const getSelectedSongIds = () => songs.filter((song) => checkedSongs[song.id]).map(s => s.id);


  // --- Event Handlers ---
  const handleFileCheck = (id: number) => {
    setCheckedSongs(prev => ({...prev, [id]: !prev[id]}));
  };
  
  const handleDeleteFile = async (id: number) => {
    await services.data.deleteSong(id);
    await loadAllData();
    toast({ title: "Success", description: "Song deleted." });
  };

  const getCurrentSearchTerm = () => {
    if (searchType === 'by-word') {
      return searchString;
    } else if (searchType === 'by-phrase') {
      const phrase = phrases.find(p => p.id === parseInt(selectedPhraseId));
      return phrase?.text;
    } else if (searchType === 'by-group') {
      const group = groups.find(g => g.id === parseInt(selectedGroupId));
      return group?.items.join(' '); // For groups, we'll highlight all words
    }
    return undefined;
  };

  const highlightSearchTerm = (text: string, searchTerm: string) => {
    if (!searchTerm) return text;
    
    // Handle multiple words (for groups)
    const terms = searchTerm.split(' ').filter(Boolean);
    let highlightedText = text;
    
    terms.forEach(term => {
      const regex = new RegExp(`\\b(${term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})\\b`, 'gi');
      highlightedText = highlightedText.replace(regex, '<mark class="bg-yellow-300 dark:bg-yellow-600">$1</mark>');
    });
    
    return highlightedText;
  };

  const handleShowFullSong = async (songTitle: string, searchTerm?: string) => {
    const song = songs.find(s => s.title === songTitle);
    if (!song) {
      toast({ title: "Error", description: "Song not found.", variant: "destructive" });
      return;
    }

    const lyrics = await services.data.getLyricsForSongs([song.id]);
    if (lyrics.length > 0) {
      setFullLyricsData({
        title: songTitle,
        lyrics: lyrics[0].content,
        searchTerm: searchTerm || getCurrentSearchTerm()
      });
      setShowFullLyricsModal(true);
    } else {
      toast({ title: "Error", description: "No lyrics found for this song.", variant: "destructive" });
    }
  };


  const handleSelectAll = (checked: boolean) => {
    const newCheckedSongs: Record<number, boolean> = {};
    songs.forEach(song => {
      newCheckedSongs[song.id] = checked;
    });
    setCheckedSongs(newCheckedSongs);
  };

  const handleApplyQuery = async () => {
    // Clear previous results and plot data
    setCurrentStatData(null);
    setCurrentPlotDataURL(null);
    setCurrentOccurrenceData(null);
    
    const selectedSongIds = getSelectedSongIds();
    if (selectedSongIds.length === 0 && queryType !== 'search-metadata') {
      toast({ title: "Error", description: "Please select at least one song to query.", variant: "destructive" });
      return;
    }

    
    let queryResult = '';

    switch (queryType) {
      case 'find-occurrences':
        queryResult = await findOccurrences();
        break;
      case 'show-all-words-distinct':
        queryResult = await services.concordance.showAllWordsDistinct(selectedSongIds, limit);
        break;
      case 'show-all-words-index':
        queryResult = await services.concordance.showAllWordsIndex(selectedSongIds, limit);
        break;
      case 'locate-word-index':
        const indexInput = indexMode === 'structural' ? `${paragraphNumber},${lineNumber},${wordPositionInLine}` : searchString;
        const indexResult = await services.concordance.locateWordByIndex(indexInput, selectedSongIds, indexMode as 'structural' | 'word', contextWords);
        if (indexResult.data.length > 0) {
          setCurrentOccurrenceData({ data: indexResult.data, totalCount: indexResult.totalCount, currentIndex: 0 });
        } else {
          setCurrentOccurrenceData(null);
        }
        queryResult = indexResult.text;
        break;
      case 'stats-count':
        const statsResult = await services.concordance.getStats(selectedSongIds, songs);
        setCurrentStatData({ type: 'word-count', data: statsResult.data });
        // Generate inline plot for word counts per song
        const statsPlotDataURL = services.plotExport.generateWordCountPlotDataURL(
          statsResult.data,
          'Word Count by Song'
        );
        setCurrentPlotDataURL(statsPlotDataURL);
        queryResult = statsResult.text;
        break;
      case 'stats-frequency':
        const frequencyResult = await services.concordance.getMostUsedWords(selectedSongIds, limit);
        setCurrentStatData({ type: 'most-used', data: frequencyResult.data });
        // Generate inline plot
        const frequencyPlotDataURL = services.plotExport.generateMostUsedWordsPlotDataURL(
          frequencyResult.data, 
          `Word Frequency List (Top ${limit})`
        );
        setCurrentPlotDataURL(frequencyPlotDataURL);
        queryResult = frequencyResult.text;
        break;
      case 'stats-word-length':
        const wordLengthResult = await services.concordance.getWordsByLength(selectedSongIds);
        setCurrentStatData({ type: 'word-length', data: wordLengthResult.data });
        // Generate inline plot
        const wordLengthPlotDataURL = services.plotExport.generateWordsByLengthPlotDataURL(
          wordLengthResult.data, 
          "Word Appearances by Length"
        );
        setCurrentPlotDataURL(wordLengthPlotDataURL);
        queryResult = wordLengthResult.text;
        break;
      case 'search-metadata':
        queryResult = await services.concordance.searchByMetadata(searchString, songs, limit);
        break;
      case 'show-full-lyrics':
        const lyricsResult = await services.concordance.showFullSongLyrics(selectedSongIds, songs);
        if (lyricsResult.data.length > 0) {
          setCurrentOccurrenceData({ data: lyricsResult.data, totalCount: lyricsResult.totalCount, currentIndex: 0 });
        } else {
          setCurrentOccurrenceData(null);
        }
        queryResult = lyricsResult.text;
        break;
      case 'show-word-index':
        if (selectedGroupId !== '') {
          // Word group case - iterate over all words in the group
          const group = groups.find(g => g.id === parseInt(selectedGroupId));
          if (group) {
            let combinedResult = `=== Word Index for Group: ${group.name} ===\n\n`;
            for (const word of group.items) {
              const wordResult = await services.concordance.showWordIndex(word, selectedSongIds, indexMode as 'structural' | 'word', limit);
              combinedResult += `--- ${word.toUpperCase()} ---\n${wordResult}\n\n`;
            }
            queryResult = combinedResult.trim();
          } else {
            queryResult = 'Selected group not found.';
          }
        } else {
          // Single word case
          const wordIndexResult = await services.concordance.showWordIndex(searchString, selectedSongIds, indexMode as 'structural' | 'word', limit);
          queryResult = wordIndexResult;
        }
        break;
      default:
        toast({ title: "Info", description: "This query type is not yet implemented." });
        return;
    }

    setResults(queryResult);
  };
  
  const findOccurrences = async () => {
      const selectedSongIds = getSelectedSongIds();
  
      if (searchType === 'by-word') {
          if (!searchString.trim()) {
              toast({ title: "Error", description: `Please enter a word to search.`, variant: "destructive" });
              return "Please enter a word to search.";
          }
          const result = await services.concordance.findWordOccurrences(searchString.trim().toLowerCase(), selectedSongIds, limit, contextWords);
          if (result.data.length > 0) {
            setCurrentOccurrenceData({ data: result.data, totalCount: result.totalCount, currentIndex: 0 });
          } else {
            setCurrentOccurrenceData(null);
          }
          return result.text;
      } else if (searchType === 'by-phrase') {
          if (!selectedPhraseId) {
              toast({ title: "Error", description: "Please select a phrase to search.", variant: "destructive" });
              return "Please select a phrase to search.";
          }
          const result = await services.concordance.findPhraseOccurrences(parseInt(selectedPhraseId), selectedSongIds, phrases, limit, contextWords);
          if (result.data.length > 0) {
            setCurrentOccurrenceData({ data: result.data, totalCount: result.totalCount, currentIndex: 0 });
          } else {
            setCurrentOccurrenceData(null);
          }
          return result.text;
      } else if (searchType === 'by-group') {
          if (!selectedGroupId) {
              toast({ title: "Error", description: "Please select a group to search.", variant: "destructive" });
              return "Please select a group to search.";
          }
          const group = groups.find(g => g.id === parseInt(selectedGroupId));
          if (!group) return "Group not found.";
          const result = await services.concordance.findGroupOccurrences(group, selectedSongIds, limit, contextWords);
          if (result.data.length > 0) {
            setCurrentOccurrenceData({ data: result.data, totalCount: result.totalCount, currentIndex: 0 });
          } else {
            setCurrentOccurrenceData(null);
          }
          return result.text;
      }
      
      return "Please select a search type.";
  }



  
  


  const resetAddSongForm = () => {
    setNewSongTitle('');
    setNewSongArtist('');
    setNewSongAlbum('');
    setNewSongYear('');
    setNewSongLyrics('');
  }

  const handleAddSong = async () => {
    if (!newSongTitle.trim() || !newSongLyrics.trim()) {
      toast({
        title: "Error",
        description: "Song title and lyrics cannot be empty.",
        variant: "destructive",
      });
      return;
    }
    const year = newSongYear ? parseInt(newSongYear, 10) : null;
    if (newSongYear && (year === null || isNaN(year) || year.toString().length !== 4)) {
        toast({
            title: "Error",
            description: "Please enter a valid 4-digit year.",
            variant: "destructive",
        });
        return;
    }

    await services.data.addSong({
      title: newSongTitle,
      artist: newSongArtist,
      album: newSongAlbum,
      release_year: year,
    }, newSongLyrics);
    
    await loadAllData();
    resetAddSongForm();
    setIsAddSongOpen(false);
    toast({
        title: "Success",
        description: `Song "${newSongTitle}" added.`,
    });
  };



  const handleAddSongFileUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const content = e.target?.result as string;
        const title = file.name.replace(/\.[^/.]+$/, ""); // Remove file extension
        setNewSongTitle(title);
        setNewSongLyrics(content);
        toast({
            title: "File loaded",
            description: "File content loaded. Please review and edit the metadata before saving.",
        });
      };
      reader.onerror = () => {
        toast({
            title: "Error",
            description: "Failed to read the file.",
            variant: "destructive",
        })
      }
      reader.readAsText(file);
    }
    if(event.target) {
        event.target.value = '';
    }
  };

  const handleAddSongFileClick = () => {
    addSongFileInputRef.current?.click();
  };

  const handleAddPhrase = async () => {
    if (!newPhrase.trim()) {
        toast({ title: "Error", description: "Phrase cannot be empty.", variant: "destructive" });
        return;
    }
    try {
      await services.data.addPhrase(newPhrase.trim());
      await loadAllData();
      setNewPhrase('');
      toast({ title: "Success", description: "Phrase added." });
    } catch(e: any) {
        toast({ title: "Error", description: e.message || "Could not add phrase.", variant: "destructive" });
    }
  };

  const handleDeletePhrase = async (id: number) => {
    await services.data.deletePhrase(id);
    await loadAllData();
  }

  const handlePhraseClick = (phraseText: string) => {
    setQueryType('find-occurrences');
    setSearchType('by-phrase');
    const phrase = phrases.find(p => p.text === phraseText);
    if(phrase) {
        setSelectedPhraseId(phrase.id.toString());
    }
    toast({
        title: "Info",
        description: `Searching for phrase: "${phraseText}". Click 'Apply Query' to see results.`,
    });
  }

  const handleAddGroup = async () => {
    if (!newGroupName.trim()) {
      toast({ title: "Error", description: "Group name cannot be empty.", variant: "destructive" });
      return;
    }
    try {
        await services.data.addGroup(newGroupName.trim());
        await loadAllData();
        setNewGroupName('');
        toast({ title: "Success", description: "Group added." });
    } catch(e: any) {
        toast({ title: "Error", description: e.message || "Could not add group.", variant: "destructive" });
    }
  };

  const handleDeleteGroup = async (id: number) => {
    await services.data.deleteGroup(id);
    if(selectedGroupId === id.toString()){
        setSelectedGroupId('');
    }
    await loadAllData();
  };

  const handleAddItemToGroup = async (groupId: number) => {
    if (!newItemText.trim()) {
      return;
    }
    try {
        await services.data.addWordToGroup(groupId, newItemText.trim());
        await loadAllData();
        setNewItemText('');
    } catch (e: any) {
        toast({ title: "Error", description: e.message || "Could not add item.", variant: "destructive"});
    }
  };

  const handleDeleteItemFromGroup = async (groupId: number, itemToDelete: string) => {
    await services.data.removeWordFromGroup(groupId, itemToDelete);
    await loadAllData();
  };
  
  const handleExportDb = async () => {
    await services.importExport.exportDb();
    toast({ title: "Success", description: "Database exported as XML."});
  }

  const handleImportDbClick = () => {
    dbImportInputRef.current?.click();
  };

  const handleExportReport = () => {
    let exportContent = results.trim();
    
    // For occurrence data (like full lyrics), export all songs, not just the current view
    if (currentOccurrenceData && currentOccurrenceData.data.length > 0) {
      exportContent = '';
      currentOccurrenceData.data.forEach((occurrence, index) => {
        if ((occurrence as any).content) {
          // Full lyrics display
          exportContent += `=== ${(occurrence as any).title || `Song ${index + 1}`} ===\n`;
          exportContent += `${(occurrence as any).content}\n\n`;
        } else {
          // Regular occurrence display  
          exportContent += `=== Occurrence ${index + 1} ===\n`;
          if (occurrence.before.length > 0) {
            exportContent += occurrence.before.join(' ') + ' ';
          }
          exportContent += `**${occurrence.match.join(' ')}** `;
          if (occurrence.after.length > 0) {
            exportContent += occurrence.after.join(' ');
          }
          exportContent += '\n\n';
        }
      });
    }
    
    if (!exportContent.trim()) {
      toast({ title: "Info", description: "No results to export." });
      return;
    }
    
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const filename = `concordance-report-${timestamp}.txt`;
    const blob = new Blob([exportContent], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
    toast({ title: "Success", description: `Report exported as ${filename}` });
  };

  const handleImportDbFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      try {
        await services.importExport.importDb(file);
        await loadAllData();
        toast({ title: "Success", description: "Database imported successfully."});
      } catch (e) {
        toast({ title: "Error", description: `Failed to import database. ${e}`, variant: "destructive"});
      }
    }
     if(event.target) {
        event.target.value = '';
    }
  }


  const handleExportPlot = () => {
    if (!currentStatData) return;
    
    try {
      if (currentStatData.type === 'most-used') {
        services.plotExport.exportMostUsedWordsPlot(currentStatData.data, `Most Used Words (Top ${limit})`);
        toast({ title: "Success", description: "Plot exported successfully as PNG image."});
      } else if (currentStatData.type === 'word-length') {
        services.plotExport.exportWordsByLengthPlot(currentStatData.data, "Word Appearances by Length");
        toast({ title: "Success", description: "Plot exported successfully as PNG image."});
      } else if (currentStatData.type === 'word-count') {
        services.plotExport.exportWordCountPlot(currentStatData.data, "Word Count by Song");
        toast({ title: "Success", description: "Plot exported successfully as PNG image."});
      }
    } catch (e) {
      toast({ title: "Error", description: "Failed to export plot.", variant: "destructive"});
    }
  }

  // Occurrence navigation functions
  const goToPreviousOccurrence = () => {
    if (!currentOccurrenceData || currentOccurrenceData.currentIndex === 0) return;
    setCurrentOccurrenceData({
      ...currentOccurrenceData,
      currentIndex: currentOccurrenceData.currentIndex - 1
    });
  };

  const goToNextOccurrence = () => {
    if (!currentOccurrenceData || currentOccurrenceData.currentIndex >= currentOccurrenceData.data.length - 1) return;
    setCurrentOccurrenceData({
      ...currentOccurrenceData,
      currentIndex: currentOccurrenceData.currentIndex + 1
    });
  };

  // Handle text selection in results
  const handleTextSelection = () => {
    const selection = window.getSelection();
    if (selection && selection.toString().trim().length > 0) {
      const selected = selection.toString().trim();
      setSelectedText(selected);
      setShowAddPhraseButton(true);
    } else {
      setSelectedText('');
      setShowAddPhraseButton(false);
    }
  };

  // Add selected text as a phrase
  const handleAddSelectedPhrase = async () => {
    if (!selectedText.trim()) return;
    
    try {
      await services.data.addPhrase(selectedText.trim());
      await loadAllData();
      toast({ 
        title: "Success", 
        description: `Added phrase: "${selectedText.trim()}"` 
      });
      setSelectedText('');
      setShowAddPhraseButton(false);
      // Clear selection
      window.getSelection()?.removeAllRanges();
    } catch (error) {
      toast({ 
        title: "Error", 
        description: "Failed to add phrase.", 
        variant: "destructive" 
      });
    }
  };


  const handleResetSearchFields = (value: string) => {
    setSearchType(value); 
    setSearchString(''); 
    setSelectedPhraseId('');
    setSelectedGroupId('');
  }

  // Helper functions to determine which controls to show
  const shouldShowLimit = () => {
    return ![
      'show-word-index', 
      'show-full-lyrics',
      'locate-word-index',
      'stats-count',
      'stats-word-length'
    ].includes(queryType);
  };

  const shouldShowContextWords = () => {
    // Hide context words for these query types
    const alwaysHideContextWords = [
      'show-word-index', 
      'show-full-lyrics', 
      'search-metadata',
      'show-all-words-distinct',
      'show-all-words-index', 
      'stats-count',
      'stats-frequency',
      'stats-word-length'
    ];
    
    if (alwaysHideContextWords.includes(queryType)) {
      return false;
    }
    
    
    return true;
  };

  const renderQueryInputs = () => {
    switch (queryType) {
        case 'find-occurrences':
            return (
                <>
                    <div className="space-y-2">
                        <Label htmlFor="search-type">Search Type</Label>
                        <Select value={searchType} onValueChange={handleResetSearchFields}>
                            <SelectTrigger id="search-type">
                                <SelectValue placeholder="Select search type" />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="by-word">By word</SelectItem>
                                <SelectItem value="by-phrase">By phrase</SelectItem>
                                <SelectItem value="by-group">By group</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="space-y-2">
                        {searchType === 'by-word' && (
                            <>
                                <Label htmlFor="search-string">Word to search</Label>
                                <Input id="search-string" placeholder="Enter a word..." value={searchString} onChange={(e) => setSearchString(e.target.value)} />
                            </>
                        )}
                        {searchType === 'by-phrase' && (
                            <>
                                <Label htmlFor="phrase-select">Select a Phrase</Label>
                                <Select value={selectedPhraseId} onValueChange={setSelectedPhraseId}>
                                    <SelectTrigger id="phrase-select">
                                        <SelectValue placeholder="Select a defined phrase" />
                                    </SelectTrigger>
                                    <SelectContent>
                                        {phrases.length === 0 && <SelectItem value="disabled" disabled>No phrases defined</SelectItem>}
                                        {phrases.map(p => (
                                            <SelectItem key={p.id} value={p.id.toString()}>{p.text}</SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </>
                        )}
                        {searchType === 'by-group' && (
                            <>
                                <Label htmlFor="group-select">Select a Group</Label>
                                <Select value={selectedGroupId} onValueChange={setSelectedGroupId}>
                                    <SelectTrigger id="group-select">
                                        <SelectValue placeholder="Select a defined group" />
                                    </SelectTrigger>
                                    <SelectContent>
                                        {groups.length === 0 && <SelectItem value="disabled" disabled>No groups defined</SelectItem>}
                                        {groups.map(g => (
                                            <SelectItem key={g.id} value={g.id.toString()}>{g.name}</SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </>
                        )}
                    </div>
                </>
            );
        case 'locate-word-index':
            return (
                <>
                    <div className="space-y-2">
                        <Label htmlFor="index-mode">Index Mode</Label>
                        <Select value={indexMode} onValueChange={setIndexMode}>
                            <SelectTrigger id="index-mode">
                                <SelectValue placeholder="Select index mode" />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="word">Word (by position number)</SelectItem>
                                <SelectItem value="structural">Structural (by paragraph & line)</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>
                    {indexMode === 'structural' ? (
                        <div className="grid grid-cols-3 gap-2">
                            <div className="space-y-2">
                                <Label htmlFor="paragraph-number">Paragraph</Label>
                                <Input 
                                    id="paragraph-number" 
                                    type="number" 
                                    placeholder="Paragraph..." 
                                    value={paragraphNumber} 
                                    onChange={(e) => setParagraphNumber(e.target.value)} 
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="line-number">Line</Label>
                                <Input 
                                    id="line-number" 
                                    type="number" 
                                    placeholder="Line..." 
                                    value={lineNumber} 
                                    onChange={(e) => setLineNumber(e.target.value)} 
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="word-position-in-line">Word (Position in line)</Label>
                                <Input 
                                    id="word-position-in-line" 
                                    type="number" 
                                    placeholder="Word position..." 
                                    value={wordPositionInLine} 
                                    onChange={(e) => setWordPositionInLine(e.target.value)} 
                                />
                            </div>
                        </div>
                    ) : (
                        <div className="space-y-2">
                            <Label htmlFor="search-string">Word Position</Label>
                            <Input id="search-string" type="number" placeholder="Enter position..." value={searchString} onChange={(e) => setSearchString(e.target.value)} />
                        </div>
                    )}
                </>
            );
        case 'search-metadata':
             return (
                <div className="space-y-2">
                    <Label htmlFor="search-string">Text to search in metadata</Label>
                    <Input id="search-string" placeholder="Enter text..." value={searchString} onChange={(e) => setSearchString(e.target.value)} />
                </div>
            );
        case 'show-word-index':
            return (
                <>
                  <div className="space-y-2">
                    <Label htmlFor="index-mode">Output Mode</Label>
                    <Select value={indexMode} onValueChange={setIndexMode}>
                      <SelectTrigger id="index-mode">
                        <SelectValue placeholder="Select output mode" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="word">Word (by global position)</SelectItem>
                        <SelectItem value="structural">Structural (by paragraph & line)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div className="space-y-2 mt-2">
                    <Label>Input Type</Label>
                    <div className="flex space-x-4">
                      <label className="flex items-center space-x-2">
                        <input 
                          type="radio" 
                          value="word" 
                          checked={selectedGroupId === ''} 
                          onChange={() => setSelectedGroupId('')}
                        />
                        <span>Single Word</span>
                      </label>
                      <label className="flex items-center space-x-2">
                        <input 
                          type="radio" 
                          value="group" 
                          checked={selectedGroupId !== ''} 
                          onChange={() => {if (groups.length > 0) setSelectedGroupId(groups[0].id.toString())}}
                        />
                        <span>Word Group</span>
                      </label>
                    </div>
                  </div>

                  {selectedGroupId === '' ? (
                    <div className="space-y-2 mt-2">
                      <Label htmlFor="search-string">Word to show in index</Label>
                      <Input id="search-string" placeholder="Enter a word..." value={searchString} onChange={(e) => setSearchString(e.target.value)} />
                    </div>
                  ) : (
                    <div className="space-y-2 mt-2">
                      <Label htmlFor="group-select">Word Group</Label>
                      <Select value={selectedGroupId} onValueChange={setSelectedGroupId}>
                        <SelectTrigger id="group-select">
                          <SelectValue placeholder="Select a word group" />
                        </SelectTrigger>
                        <SelectContent>
                          {groups.map((group) => (
                            <SelectItem key={group.id} value={group.id.toString()}>
                              {group.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  )}
                </>
            );
        default:
            return null; // No inputs for other query types
    }
  }


  if (!dbReady) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-background">
        <Loader2 className="h-12 w-12 animate-spin text-primary" />
        <p className="ml-4 text-lg">Initializing Database...</p>
      </div>
    );
  }

  return (
    <>
      <div className="min-h-screen bg-background p-4 sm:p-6 md:p-8 font-body">
        <header className="mb-6 flex items-center justify-between">
          <h1 className="text-4xl font-bold text-primary font-headline">
            Lyrics Explorer
          </h1>
        </header>

        <main className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Left Column: Controls */}
          <div className="xl:col-span-1 flex flex-col gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Files</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2 mb-4 flex-wrap">
                  <Button variant="outline" size="sm" onClick={() => setIsAddSongOpen(true)}>
                    <PlusCircle className="mr-2" /> Add Song
                  </Button>
                  <Button onClick={() => handleSelectAll(true)} variant="secondary" size="sm">Select All</Button>
                  <Button onClick={() => handleSelectAll(false)} variant="secondary" size="sm">Deselect All</Button>
                </div>
                <ScrollArea className="h-48 pr-3">
                  <div className="space-y-2">
                    {songs.length === 0 && (
                      <p className="text-sm text-muted-foreground text-center pt-4">No songs added yet.</p>
                    )}
                    {songs.map((song) => (
                      <div
                        key={song.id}
                        className="flex items-center justify-between p-2 rounded-md hover:bg-muted"
                      >
                        <div className="flex items-center gap-3">
                          <Checkbox
                            id={`song-${song.id}`}
                            checked={!!checkedSongs[song.id]}
                            onCheckedChange={() => handleFileCheck(song.id)}
                          />
                          <Label htmlFor={`song-${song.id}`} className="cursor-pointer">
                            {song.title}
                          </Label>
                        </div>
                        <Button variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground hover:text-destructive" onClick={() => handleDeleteFile(song.id)}>
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Query</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="query-type">Query Type</Label>
                  <Select value={queryType} onValueChange={setQueryType}>
                    <SelectTrigger id="query-type">
                      <SelectValue placeholder="Select query type" />
                    </SelectTrigger>
                    <SelectContent>
                      {/* Basic Content Display */}
                      <SelectItem value="show-full-lyrics">Show full song lyrics</SelectItem>
                      <SelectItem value="search-metadata">Search by metadata (title, artist, album, year)</SelectItem>
                      
                      {/* Concordance & Word Finding */}
                      <SelectItem value="find-occurrences">Search by word/group/phrase</SelectItem>
                      
                      {/* Word Lists & Indexes */}
                      <SelectItem value="show-all-words-distinct">Show all unique words</SelectItem>
                      <SelectItem value="show-all-words-index">Present words by index</SelectItem>
                      <SelectItem value="show-word-index">Show word index</SelectItem>
                      <SelectItem value="locate-word-index">Search word by index</SelectItem>
                      
                      {/* Statistics & Analysis */}
                      <SelectItem value="stats-count">Statistics - word count</SelectItem>
                      <SelectItem value="stats-frequency">Statistics - word frequency list</SelectItem>
                      <SelectItem value="stats-word-length">Statistics - word appearances by length</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {renderQueryInputs()}
                
                {shouldShowLimit() && (
                  <div className="space-y-2">
                    <Label htmlFor="limit">Limit</Label>
                    <Input id="limit" type="number" value={limit} onChange={(e) => setLimit(Math.max(1, parseInt(e.target.value, 10) || 1))} />
                  </div>
                )}

                {shouldShowContextWords() && (
                  <div className="space-y-2">
                    <Label htmlFor="context-words">Context Size (words)</Label>
                    <Input 
                      id="context-words" 
                      type="number" 
                      value={contextWords} 
                      onChange={(e) => setContextWords(Math.max(1, parseInt(e.target.value, 10) || 5))} 
                      placeholder="Number of words before/after match"
                    />
                  </div>
                )}

                <Button className="w-full" onClick={handleApplyQuery}>Apply Query</Button>
              </CardContent>
            </Card>
          </div>

          {/* Middle Column: Results */}
          <div className="xl:col-span-1">
            <Card className="h-[80vh]">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg">Query Results</CardTitle>
                  {results && (
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={handleExportReport}
                      className="text-xs"
                    >
                      Export Report
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="p-4 h-[calc(80vh-4rem)] overflow-hidden">
                <ScrollArea className="h-full w-full">
                  <div className="space-y-2">
                    {/* Show occurrence navigation if available */}
                    {currentOccurrenceData && currentOccurrenceData.data.length > 0 ? (
                      <div className="space-y-4">
                        {/* Navigation header */}
                        <div className="flex items-center justify-between border-b pb-2">
                          <div className="text-sm text-muted-foreground">
                            Showing {currentOccurrenceData.currentIndex + 1} of {currentOccurrenceData.data.length} occurrences
                            {currentOccurrenceData.totalCount > currentOccurrenceData.data.length && 
                              ` (${currentOccurrenceData.totalCount} total found, limited to ${limit})`
                            }
                          </div>
                          <div className="flex space-x-2">
                            <Button 
                              size="sm" 
                              variant="outline"
                              onClick={goToPreviousOccurrence}
                              disabled={currentOccurrenceData.currentIndex === 0}
                            >
                              ← Previous
                            </Button>
                            <Button 
                              size="sm" 
                              variant="outline"
                              onClick={goToNextOccurrence}
                              disabled={currentOccurrenceData.currentIndex >= currentOccurrenceData.data.length - 1}
                            >
                              Next →
                            </Button>
                          </div>
                        </div>

                        {/* Current occurrence display */}
                        {(() => {
                          const occurrence = currentOccurrenceData.data[currentOccurrenceData.currentIndex];
                          return (
                            <div className="bg-gray-50 dark:bg-gray-900/50 p-4 rounded-lg">
                              <div className="flex justify-between items-center mb-2">
                                <h4 className="font-semibold text-blue-600 dark:text-blue-400">
                                  {occurrence.songTitle}
                                </h4>
                                <div className="flex items-center gap-2">
                                  {!(occurrence as any).content && (
                                    <Button
                                      variant="outline"
                                      size="sm"
                                      onClick={() => handleShowFullSong(occurrence.songTitle, occurrence.word)}
                                      className="text-xs"
                                    >
                                      Show full song
                                    </Button>
                                  )}
                                  <span className="text-sm text-muted-foreground">
                                  {(occurrence as any).content ? (
                                    "Full Song"
                                  ) : occurrence.before.length === 0 && occurrence.after.length === 0 ? (
                                    // Structural mode - only show verse and line
                                    `Verse ${occurrence.verseNumber || (occurrence as any).paragraphNumber} • Line ${occurrence.lineNumber}`
                                  ) : (
                                    // Regular concordance mode - show verse, line, word index
                                    <>
                                      {occurrence.verseNumber !== undefined && occurrence.verseNumber !== null && `Verse ${occurrence.verseNumber} • `}
                                      {`Line ${occurrence.lineNumber}`}
                                      {occurrence.wordPositionInSong && ` • Word ${occurrence.wordPositionInSong}`}
                                    </>
                                  )}
                                  </span>
                                </div>
                              </div>
                              <div 
                                className="font-mono text-sm leading-relaxed select-text cursor-text"
                                onMouseUp={handleTextSelection}
                                onKeyUp={handleTextSelection}
                              >
                                {(occurrence as any).content ? (
                                  // Full lyrics display
                                  <div className="whitespace-pre-wrap text-gray-800 dark:text-gray-200 max-h-96 overflow-y-auto">
                                    {(occurrence as any).content}
                                  </div>
                                ) : occurrence.before.length === 0 && occurrence.after.length === 0 ? (
                                  // Structural mode - show entire line without highlighting
                                  <span className="text-gray-800 dark:text-gray-200">
                                    {occurrence.match.join(' ')}
                                  </span>
                                ) : (
                                  // Context display for regular concordance
                                  <>
                                    <span className="text-gray-600 dark:text-gray-400">
                                      {occurrence.before.join(' ')}
                                    </span>
                                    <span className="bg-yellow-200 dark:bg-yellow-800 px-1 rounded font-bold">
                                      {occurrence.match.join(' ')}
                                    </span>
                                    <span className="text-gray-600 dark:text-gray-400">
                                      {occurrence.after.join(' ')}
                                    </span>
                                  </>
                                )}
                              </div>
                              {showAddPhraseButton && selectedText && (
                                <div className="mt-2 flex items-center space-x-2">
                                  <Button 
                                    size="sm" 
                                    variant="outline"
                                    onClick={handleAddSelectedPhrase}
                                    className="text-xs"
                                  >
                                    + Add "{selectedText.length > 20 ? selectedText.substring(0, 20) + '...' : selectedText}" to Phrases
                                  </Button>
                                  <Button 
                                    size="sm" 
                                    variant="ghost"
                                    onClick={() => {
                                      setSelectedText('');
                                      setShowAddPhraseButton(false);
                                      window.getSelection()?.removeAllRanges();
                                    }}
                                    className="text-xs"
                                  >
                                    Cancel
                                  </Button>
                                </div>
                              )}
                            </div>
                          );
                        })()}
                      </div>
                    ) : results ? (
                      <div 
                        className="whitespace-pre-wrap font-mono text-sm select-text cursor-text"
                        onMouseUp={handleTextSelection}
                        onKeyUp={handleTextSelection}
                      >
                        {results.split('\n').map((line, index) => (
                          <div key={index} className={`${
                            line.startsWith('===') ? 'font-bold text-primary mt-2' :
                            line.startsWith('---') ? 'font-semibold text-muted-foreground' :
                            line.startsWith('[') ? 'text-blue-600 dark:text-blue-400' :
                            line.startsWith('  ') ? 'ml-4 text-sm' :
                            ''
                          }`}>
                            {line.split(/(\*\*[^*]+\*\*)/).map((part, partIndex) => 
                              part.startsWith('**') && part.endsWith('**') ? (
                                <span key={partIndex} className="bg-yellow-200 dark:bg-yellow-800 px-1 rounded font-bold">
                                  {part.slice(2, -2)}
                                </span>
                              ) : part
                            )}
                          </div>
                        ))}
                        {showAddPhraseButton && selectedText && (
                          <div className="mt-4 pt-2 border-t flex items-center space-x-2">
                            <Button 
                              size="sm" 
                              variant="outline"
                              onClick={handleAddSelectedPhrase}
                              className="text-xs"
                            >
                              + Add "{selectedText.length > 20 ? selectedText.substring(0, 20) + '...' : selectedText}" to Phrases
                            </Button>
                            <Button 
                              size="sm" 
                              variant="ghost"
                              onClick={() => {
                                setSelectedText('');
                                setShowAddPhraseButton(false);
                                window.getSelection()?.removeAllRanges();
                              }}
                              className="text-xs"
                            >
                              Cancel
                            </Button>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="text-center text-muted-foreground py-8">
                        <p>Query results will be displayed here.</p>
                        <p className="text-sm mt-2">Select songs and run a query to see concordance results.</p>
                      </div>
                    )}
                    {currentPlotDataURL && (
                      <div className="mt-4 pt-4 border-t">
                        <div className="mb-4">
                          <img 
                            src={currentPlotDataURL} 
                            alt="Statistical Plot" 
                            className="w-full h-auto rounded-md border"
                            style={{ maxHeight: '400px', objectFit: 'contain' }}
                          />
                        </div>
                      </div>
                    )}
                    {currentStatData && (
                      <div className="mt-4 pt-4 border-t">
                        <Button 
                          onClick={handleExportPlot}
                          className="w-full"
                          variant="outline"
                        >
                          Export as Plot
                        </Button>
                      </div>
                    )}
                  </div>
                </ScrollArea>
              </CardContent>
            </Card>
          </div>

          {/* Right Column: Groups & DB */}
          <div className="xl:col-span-1 flex flex-col gap-6">
            <Card>
              <CardContent className="p-2">
                <Tabs defaultValue="groups">
                  <TabsList className="grid w-full grid-cols-2">
                    <TabsTrigger value="groups">Groups</TabsTrigger>
                    <TabsTrigger value="phrases">Phrases</TabsTrigger>
                  </TabsList>
                  <TabsContent value="groups" className="p-4">
                    <div className="space-y-4">
                        <div className="flex items-center gap-2">
                            <Input 
                                placeholder="New group name" 
                                value={newGroupName} 
                                onChange={(e) => setNewGroupName(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleAddGroup()}
                            />
                            <Button onClick={handleAddGroup}>Add Group</Button>
                        </div>
                        <ScrollArea className="h-64 pr-3">
                            {groups.length === 0 ? (
                                <p className="text-sm text-muted-foreground text-center pt-4">No groups created yet.</p>
                            ) : (
                                <Accordion type="single" collapsible className="w-full">
                                    {groups.map(group => (
                                        <AccordionItem value={`group-${group.id}`} key={group.id}>
                                            <AccordionTrigger className='flex justify-between'>
                                                <span className="truncate flex-1 text-left">{group.name}</span>
                                            </AccordionTrigger>
                                            <AccordionContent>
                                                <div className="space-y-2 p-2 bg-muted/50 rounded-md">
                                                     <div className="flex items-center gap-2">
                                                        <Input 
                                                            placeholder="Add word/phrase..." 
                                                            value={newItemText}
                                                            onChange={(e) => setNewItemText(e.target.value)}
                                                            onKeyDown={(e) => e.key === 'Enter' && handleAddItemToGroup(group.id)}
                                                        />
                                                        <Button size="sm" onClick={() => handleAddItemToGroup(group.id)}>Add</Button>
                                                    </div>
                                                    {group.items.length === 0 ? (
                                                        <p className="text-xs text-muted-foreground text-center pt-2">No items in this group.</p>
                                                    ) : (
                                                        <div className="space-y-1 pt-2">
                                                            {group.items.map(item => (
                                                                <div key={item} className="flex items-center justify-between text-sm p-1 rounded-md hover:bg-background group">
                                                                    <span>{item}</span>
                                                                    <Button variant="ghost" size="icon" className="h-6 w-6 opacity-0 group-hover:opacity-100" onClick={() => handleDeleteItemFromGroup(group.id, item)}>
                                                                        <Trash2 className="h-3 w-3" />
                                                                    </Button>
                                                                </div>
                                                            ))}
                                                        </div>
                                                    )}
                                                </div>
                                                <Button variant="destructive" size="sm" className="w-full mt-2" onClick={() => handleDeleteGroup(group.id)}>Delete Group</Button>
                                            </AccordionContent>
                                        </AccordionItem>
                                    ))}
                                </Accordion>
                            )}
                        </ScrollArea>
                    </div>
                  </TabsContent>
                  <TabsContent value="phrases" className="p-4">
                     <div className="space-y-4">
                        <div className="flex items-center gap-2">
                            <Input 
                                placeholder="Define a new phrase" 
                                value={newPhrase} 
                                onChange={(e) => setNewPhrase(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleAddPhrase()}
                            />
                            <Button onClick={handleAddPhrase}>Add Phrase</Button>
                        </div>
                        <ScrollArea className="h-72 pr-3">
                            <div className="space-y-2">
                                {phrases.length === 0 ? (
                                    <p className="text-sm text-muted-foreground text-center pt-4">No phrases defined yet.</p>
                                ) : (
                                    phrases.map(phrase => (
                                        <div key={phrase.id} className="flex items-center justify-between p-2 rounded-md hover:bg-muted group">
                                            <span 
                                                className="cursor-pointer hover:underline"
                                                onClick={() => handlePhraseClick(phrase.text)}
                                            >
                                                {phrase.text}
                                            </span>
                                            <Button 
                                                variant="ghost" 
                                                size="icon" 
                                                className="h-8 w-8 text-muted-foreground hover:text-destructive opacity-0 group-hover:opacity-100"
                                                onClick={() => handleDeletePhrase(phrase.id)}
                                            >
                                                <Trash2 className="h-4 w-4" />
                                            </Button>
                                        </div>
                                    ))
                                )}
                            </div>
                        </ScrollArea>
                    </div>
                  </TabsContent>
                </Tabs>
              </CardContent>
            </Card>

            <Card>
               <CardHeader>
                <CardTitle>Database</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-2">
                 <Button variant="secondary" className="bg-green-600/10 text-green-700 hover:bg-green-600/20" onClick={handleImportDbClick}>
                  <FileUp className="mr-2" /> Import Database From XML
                </Button>
                <input
                    type="file"
                    ref={dbImportInputRef}
                    onChange={handleImportDbFile}
                    className="hidden"
                    accept=".xml,application/xml"
                  />
                <Button variant="secondary" className="bg-green-700 text-white hover:bg-green-800" onClick={handleExportDb}>
                  <FileDown className="mr-2" /> Export Database To XML
                </Button>
              </CardContent>
            </Card>
          </div>
        </main>
      </div>

       {/* Add Song Dialog */}
      <Dialog open={isAddSongOpen} onOpenChange={setIsAddSongOpen}>
        <DialogContent className="sm:max-w-[600px]">
          <DialogHeader>
            <DialogTitle>Add a New Song</DialogTitle>
            <DialogDescription>
              Enter the song details below or upload a text file. Click save when you're done.
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid grid-cols-4 items-center gap-4">
              <Label className="text-right">
                Upload File
              </Label>
              <div className="col-span-3">
                <Button variant="outline" size="sm" onClick={handleAddSongFileClick}>
                  <Upload className="mr-2 h-4 w-4" /> Upload Text File
                </Button>
                <input
                  type="file"
                  ref={addSongFileInputRef}
                  onChange={handleAddSongFileUpload}
                  className="hidden"
                  accept=".txt"
                />
                <p className="text-xs text-muted-foreground mt-1">
                  Upload a .txt file to auto-fill title and lyrics
                </p>
              </div>
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="song-title" className="text-right">
                Title
              </Label>
              <Input
                id="song-title"
                value={newSongTitle}
                onChange={(e) => setNewSongTitle(e.target.value)}
                className="col-span-3"
                placeholder="e.g., Yesterday"
              />
            </div>
             <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="song-artist" className="text-right">
                Artist
              </Label>
              <Input
                id="song-artist"
                value={newSongArtist}
                onChange={(e) => setNewSongArtist(e.target.value)}
                className="col-span-3"
                placeholder="e.g., The Beatles"
              />
            </div>
             <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="song-album" className="text-right">
                Album
              </Label>
              <Input
                id="song-album"
                value={newSongAlbum}
                onChange={(e) => setNewSongAlbum(e.target.value)}
                className="col-span-3"
                placeholder="e.g., Help!"
              />
            </div>
             <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="song-year" className="text-right">
                Year
              </Label>
              <Input
                id="song-year"
                value={newSongYear}
                onChange={(e) => setNewSongYear(e.target.value)}
                className="col-span-3"
                placeholder="e.g., 1965"
                type="number"
              />
            </div>
            <div className="grid grid-cols-4 items-start gap-4">
              <Label htmlFor="song-lyrics" className="text-right pt-2">
                Lyrics
              </Label>
              <Textarea
                id="song-lyrics"
                value={newSongLyrics}
                onChange={(e) => setNewSongLyrics(e.target.value)}
                className="col-span-3 min-h-[200px]"
                placeholder="Yesterday, all my troubles seemed so far away..."
              />
            </div>
          </div>
          <DialogFooter>
            <DialogClose asChild>
                <Button type="button" variant="secondary" onClick={resetAddSongForm}>
                Cancel
                </Button>
            </DialogClose>
            <Button type="submit" onClick={handleAddSong}>Save Song</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Full Lyrics Modal */}
      <Dialog open={showFullLyricsModal} onOpenChange={setShowFullLyricsModal}>
        <DialogContent className="max-w-4xl max-h-[80vh]">
          <DialogHeader>
            <DialogTitle>Full Lyrics - {fullLyricsData?.title}</DialogTitle>
            <DialogDescription>
              Complete lyrics with scroll capabilities
            </DialogDescription>
          </DialogHeader>
                  <ScrollArea className="h-[60vh] w-full rounded-md border p-4">
          <div 
            className="whitespace-pre-wrap font-mono text-sm leading-relaxed"
            dangerouslySetInnerHTML={{
              __html: fullLyricsData?.searchTerm 
                ? highlightSearchTerm(fullLyricsData.lyrics, fullLyricsData.searchTerm)
                : fullLyricsData?.lyrics || ''
            }}
          />
        </ScrollArea>
          <DialogFooter>
            <DialogClose asChild>
              <Button variant="outline">Close</Button>
            </DialogClose>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
