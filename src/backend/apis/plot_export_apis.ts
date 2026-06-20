export class PlotExportService {

  exportMostUsedWordsPlot(data: Array<{word: string, count: number, percentage: number}>, title: string = 'Most Used Words'): void {
    const canvas = this.createCanvas();
    const ctx = canvas.getContext('2d')!;
    
    const padding = 60;
    const bottomPadding = 100;
    const chartWidth = canvas.width - 2 * padding;
    const chartHeight = canvas.height - padding - bottomPadding;
    
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    ctx.fillStyle = '#333333';
    ctx.font = 'bold 20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(title, canvas.width / 2, 30);
    
    if (data.length === 0) {
      ctx.font = '16px Arial';
      ctx.fillText('No data available', canvas.width / 2, canvas.height / 2);
      this.downloadCanvas(canvas, 'most-used-words-plot.png');
      return;
    }
    
    const maxCount = Math.max(...data.map(d => d.count));
    const barWidth = Math.max(30, chartWidth / data.length - 10);
    const barSpacing = (chartWidth - barWidth * data.length) / (data.length + 1);
    
    data.forEach((item, index) => {
      const barHeight = (item.count / maxCount) * (chartHeight - 20);
      const x = padding + barSpacing + index * (barWidth + barSpacing);
      const y = padding + chartHeight - barHeight;
      
      ctx.fillStyle = `hsl(${(index * 137.5) % 360}, 70%, 50%)`;
      ctx.fillRect(x, y, barWidth, barHeight);
      
      ctx.fillStyle = '#333333';
      ctx.font = '12px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(item.count.toString(), x + barWidth / 2, y - 5);
      
      ctx.save();
      ctx.translate(x + barWidth / 2, padding + chartHeight + 20);
      ctx.rotate(-Math.PI / 4);
      ctx.textAlign = 'right';
      ctx.fillText(item.word, 0, 0);
      ctx.restore();
    });
    
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(padding, padding);
    ctx.lineTo(padding, padding + chartHeight);
    ctx.lineTo(padding + chartWidth, padding + chartHeight);
    ctx.stroke();
    
    ctx.fillStyle = '#666666';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 5; i++) {
      const value = Math.round((maxCount / 5) * i);
      const y = padding + chartHeight - (i / 5) * (chartHeight - 20);
      ctx.fillText(value.toString(), padding - 10, y + 4);
    }
    
    this.downloadCanvas(canvas, 'most-used-words-plot.png');
  }

  generateMostUsedWordsPlotDataURL(data: Array<{word: string, count: number, percentage: number}>, title: string = 'Most Used Words'): string {
    const canvas = this.createCanvas();
    const ctx = canvas.getContext('2d')!;
    
    const padding = 60;
    const bottomPadding = 100;
    const chartWidth = canvas.width - 2 * padding;
    const chartHeight = canvas.height - padding - bottomPadding;
    
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    ctx.fillStyle = '#333333';
    ctx.font = 'bold 20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(title, canvas.width / 2, 30);
    
    if (data.length === 0) {
      ctx.font = '16px Arial';
      ctx.fillText('No data available', canvas.width / 2, canvas.height / 2);
      return canvas.toDataURL('image/png');
    }
    
    const maxCount = Math.max(...data.map(d => d.count));
    const barWidth = Math.max(30, chartWidth / data.length - 10);
    const barSpacing = (chartWidth - barWidth * data.length) / (data.length + 1);
    
    data.forEach((item, index) => {
      const barHeight = (item.count / maxCount) * (chartHeight - 20);
      const x = padding + barSpacing + index * (barWidth + barSpacing);
      const y = padding + chartHeight - barHeight;
      
      ctx.fillStyle = `hsl(${(index * 137.5) % 360}, 70%, 50%)`;
      ctx.fillRect(x, y, barWidth, barHeight);
      
      ctx.fillStyle = '#333333';
      ctx.font = '12px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(item.count.toString(), x + barWidth / 2, y - 5);
      
      ctx.save();
      ctx.translate(x + barWidth / 2, padding + chartHeight + 20);
      ctx.rotate(-Math.PI / 4);
      ctx.textAlign = 'right';
      ctx.fillText(item.word, 0, 0);
      ctx.restore();
    });
    
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(padding, padding);
    ctx.lineTo(padding, padding + chartHeight);
    ctx.lineTo(padding + chartWidth, padding + chartHeight);
    ctx.stroke();
    
    ctx.fillStyle = '#666666';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 5; i++) {
      const value = Math.round((maxCount / 5) * i);
      const y = padding + chartHeight - (i / 5) * (chartHeight - 20);
      ctx.fillText(value.toString(), padding - 10, y + 4);
    }
    
    return canvas.toDataURL('image/png');
  }

  exportWordsByLengthPlot(data: Array<{length: number, count: number, words: string[]}>, title: string = 'Word Appearances by Length'): void {
    const canvas = this.createCanvas();
    const ctx = canvas.getContext('2d')!;
    
    // Chart dimensions
    const padding = 60;
    const chartWidth = canvas.width - 2 * padding;
    const chartHeight = canvas.height - 2 * padding;
    
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    ctx.fillStyle = '#333333';
    ctx.font = 'bold 20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(title, canvas.width / 2, 30);
    
    if (data.length === 0) {
      ctx.font = '16px Arial';
      ctx.fillText('No data available', canvas.width / 2, canvas.height / 2);
      this.downloadCanvas(canvas, 'words-by-length-plot.png');
      return;
    }
    
    const maxCount = Math.max(...data.map(d => d.count));
    const barWidth = Math.max(20, chartWidth / data.length - 5);
    const barSpacing = (chartWidth - barWidth * data.length) / (data.length + 1);
    
    data.forEach((item, index) => {
      const barHeight = (item.count / maxCount) * (chartHeight - 40);
      const x = padding + barSpacing + index * (barWidth + barSpacing);
      const y = padding + chartHeight - barHeight - 20;
      
      ctx.fillStyle = `hsl(${210 + (index * 20) % 120}, 60%, 55%)`;
      ctx.fillRect(x, y, barWidth, barHeight);
      
      ctx.fillStyle = '#333333';
      ctx.font = '12px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(item.count.toString(), x + barWidth / 2, y - 5);
      
      ctx.fillText(`${item.length}`, x + barWidth / 2, padding + chartHeight + 15);
    });
    
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(padding, padding);
    ctx.lineTo(padding, padding + chartHeight);
    ctx.lineTo(padding + chartWidth, padding + chartHeight);
    ctx.stroke();
    
    ctx.fillStyle = '#666666';
    ctx.font = '14px Arial';
    ctx.textAlign = 'center';
    ctx.fillText('Word Length (characters)', canvas.width / 2, canvas.height - 10);
    
    ctx.save();
    ctx.translate(15, canvas.height / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText('Number of Occurrences', 0, 0);
    ctx.restore();
    
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 5; i++) {
      const value = Math.round((maxCount / 5) * i);
      const y = padding + chartHeight - (i / 5) * (chartHeight - 20);
      ctx.fillText(value.toString(), padding - 10, y + 4);
    }
    
    this.downloadCanvas(canvas, 'words-by-length-plot.png');
  }

  generateWordsByLengthPlotDataURL(data: Array<{length: number, count: number, words: string[]}>, title: string = 'Word Appearances by Length'): string {
    const canvas = this.createCanvas();
    const ctx = canvas.getContext('2d')!;
    
    // Chart dimensions
    const padding = 60;
    const chartWidth = canvas.width - 2 * padding;
    const chartHeight = canvas.height - 2 * padding;
    
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    ctx.fillStyle = '#333333';
    ctx.font = 'bold 20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(title, canvas.width / 2, 30);
    
    if (data.length === 0) {
      ctx.font = '16px Arial';
      ctx.fillText('No data available', canvas.width / 2, canvas.height / 2);
      return canvas.toDataURL('image/png');
    }
    
    const maxCount = Math.max(...data.map(d => d.count));
    const barWidth = Math.max(20, chartWidth / data.length - 5);
    const barSpacing = (chartWidth - barWidth * data.length) / (data.length + 1);
    
    data.forEach((item, index) => {
      const barHeight = (item.count / maxCount) * (chartHeight - 40);
      const x = padding + barSpacing + index * (barWidth + barSpacing);
      const y = padding + chartHeight - barHeight - 20;
      
      ctx.fillStyle = `hsl(${210 + (index * 20) % 120}, 60%, 55%)`;
      ctx.fillRect(x, y, barWidth, barHeight);
      
      ctx.fillStyle = '#333333';
      ctx.font = '12px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(item.count.toString(), x + barWidth / 2, y - 5);
      
      ctx.fillText(`${item.length}`, x + barWidth / 2, padding + chartHeight + 15);
    });
    
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(padding, padding);
    ctx.lineTo(padding, padding + chartHeight);
    ctx.lineTo(padding + chartWidth, padding + chartHeight);
    ctx.stroke();
    
    ctx.fillStyle = '#666666';
    ctx.font = '14px Arial';
    ctx.textAlign = 'center';
    ctx.fillText('Word Length (characters)', canvas.width / 2, canvas.height - 10);
    
    ctx.save();
    ctx.translate(15, canvas.height / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText('Number of Occurrences', 0, 0);
    ctx.restore();
    
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 5; i++) {
      const value = Math.round((maxCount / 5) * i);
      const y = padding + chartHeight - (i / 5) * (chartHeight - 20);
      ctx.fillText(value.toString(), padding - 10, y + 4);
    }
    
    return canvas.toDataURL('image/png');
  }

  private createCanvas(): HTMLCanvasElement {
    const canvas = document.createElement('canvas');
    canvas.width = 800;
    canvas.height = 600;
    return canvas;
  }

  private downloadCanvas(canvas: HTMLCanvasElement, filename: string): void {
    canvas.toBlob((blob) => {
      if (blob) {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        URL.revokeObjectURL(url);
      }
    }, 'image/png');
  }

  exportWordCountPlot(data: Array<{song: string, count: number}>, title: string = 'Word Count by Song'): void {
    const canvas = this.createCanvas();
    const ctx = canvas.getContext('2d')!;
    
    // Chart dimensions (extra bottom padding for song titles)
    const padding = 60;
    const bottomPadding = 120; // Extra space for song titles
    const chartWidth = canvas.width - 2 * padding;
    const chartHeight = canvas.height - padding - bottomPadding;
    
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    ctx.fillStyle = '#333333';
    ctx.font = 'bold 20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(title, canvas.width / 2, 30);
    
    if (data.length === 0) {
      ctx.font = '16px Arial';
      ctx.fillText('No data available', canvas.width / 2, canvas.height / 2);
      this.downloadCanvas(canvas, 'word-count-plot.png');
      return;
    }
    
    const maxCount = Math.max(...data.map(d => d.count));
    const barWidth = Math.max(40, chartWidth / data.length - 20);
    const barSpacing = (chartWidth - barWidth * data.length) / (data.length + 1);
    
    data.forEach((item, index) => {
      const barHeight = (item.count / maxCount) * (chartHeight - 20);
      const x = padding + barSpacing + index * (barWidth + barSpacing);
      const y = padding + chartHeight - barHeight;
      
      ctx.fillStyle = `hsl(${(index * 60 + 200) % 360}, 70%, 55%)`;
      ctx.fillRect(x, y, barWidth, barHeight);
      
      ctx.fillStyle = '#333333';
      ctx.font = 'bold 12px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(item.count.toString(), x + barWidth / 2, y - 5);
      
      ctx.save();
      ctx.translate(x + barWidth / 2, padding + chartHeight + 20);
      ctx.rotate(-Math.PI / 4);
      ctx.font = '11px Arial';
      ctx.fillStyle = '#555555';
      ctx.textAlign = 'right';
      ctx.fillText(item.song, 0, 0);
      ctx.restore();
    });
    
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(padding, padding);
    ctx.lineTo(padding, padding + chartHeight);
    ctx.lineTo(padding + chartWidth, padding + chartHeight);
    ctx.stroke();
    
    ctx.fillStyle = '#666666';
    ctx.font = '14px Arial';
    ctx.textAlign = 'center';
    ctx.fillText('Songs', canvas.width / 2, canvas.height - 10);
    
    ctx.save();
    ctx.translate(15, canvas.height / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText('Word Count', 0, 0);
    ctx.restore();
    
    ctx.font = '11px Arial';
    ctx.fillStyle = '#666666';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 5; i++) {
      const value = Math.round((maxCount / 5) * i);
      const y = padding + chartHeight - (chartHeight / 5) * i;
      ctx.fillText(value.toString(), padding - 5, y + 3);
      
      if (i > 0) {
        ctx.strokeStyle = '#e0e0e0';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(padding, y);
        ctx.lineTo(padding + chartWidth, y);
        ctx.stroke();
      }
    }
    
    this.downloadCanvas(canvas, 'word-count-plot.png');
  }

  generateWordCountPlotDataURL(data: Array<{song: string, count: number}>, title: string = 'Word Count by Song'): string {
    const canvas = this.createCanvas();
    const ctx = canvas.getContext('2d')!;
    
    // Chart dimensions (extra bottom padding for song titles)
    const padding = 60;
    const bottomPadding = 120; // Extra space for song titles
    const chartWidth = canvas.width - 2 * padding;
    const chartHeight = canvas.height - padding - bottomPadding;
    
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    ctx.fillStyle = '#333333';
    ctx.font = 'bold 20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(title, canvas.width / 2, 30);
    
    if (data.length === 0) {
      ctx.font = '16px Arial';
      ctx.fillText('No data available', canvas.width / 2, canvas.height / 2);
      return canvas.toDataURL('image/png');
    }
    
    const maxCount = Math.max(...data.map(d => d.count));
    const barWidth = Math.max(40, chartWidth / data.length - 20);
    const barSpacing = (chartWidth - barWidth * data.length) / (data.length + 1);
    
    data.forEach((item, index) => {
      const barHeight = (item.count / maxCount) * (chartHeight - 20);
      const x = padding + barSpacing + index * (barWidth + barSpacing);
      const y = padding + chartHeight - barHeight;
      
      ctx.fillStyle = `hsl(${(index * 60 + 200) % 360}, 70%, 55%)`;
      ctx.fillRect(x, y, barWidth, barHeight);
      
      ctx.fillStyle = '#333333';
      ctx.font = 'bold 12px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(item.count.toString(), x + barWidth / 2, y - 5);
      
      ctx.save();
      ctx.translate(x + barWidth / 2, padding + chartHeight + 20);
      ctx.rotate(-Math.PI / 4);
      ctx.font = '11px Arial';
      ctx.fillStyle = '#555555';
      ctx.textAlign = 'right';
      ctx.fillText(item.song, 0, 0);
      ctx.restore();
    });
    
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(padding, padding);
    ctx.lineTo(padding, padding + chartHeight);
    ctx.lineTo(padding + chartWidth, padding + chartHeight);
    ctx.stroke();
    
    ctx.fillStyle = '#666666';
    ctx.font = '14px Arial';
    ctx.textAlign = 'center';
    ctx.fillText('Songs', canvas.width / 2, canvas.height - 10);
    
    ctx.save();
    ctx.translate(15, canvas.height / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText('Word Count', 0, 0);
    ctx.restore();
    
    ctx.font = '11px Arial';
    ctx.fillStyle = '#666666';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 5; i++) {
      const value = Math.round((maxCount / 5) * i);
      const y = padding + chartHeight - (chartHeight / 5) * i;
      ctx.fillText(value.toString(), padding - 5, y + 3);
      
      if (i > 0) {
        ctx.strokeStyle = '#e0e0e0';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(padding, y);
        ctx.lineTo(padding + chartWidth, y);
        ctx.stroke();
      }
    }
    
    return canvas.toDataURL('image/png');
  }
}

export const plotExportService = new PlotExportService();