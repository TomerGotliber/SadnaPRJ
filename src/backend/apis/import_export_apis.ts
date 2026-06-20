import { API_BASE } from './http';

// Backup / restore service.
//
// XML serialization and parsing now happen in the Python backend. This client
// just streams the XML file to/from the browser:
//   - exportDb downloads the XML produced by GET /api/export.xml
//   - importDb uploads the chosen file to POST /api/import
export class ImportExportService {

  async exportDb(): Promise<void> {
    const res = await fetch(`${API_BASE}/api/export.xml`);
    if (!res.ok) {
      throw new Error(`Export failed: ${res.status} ${res.statusText}`);
    }
    const xmlString = await res.text();
    const blob = new Blob([xmlString], { type: 'application/xml' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'backup.xml';
    a.click();
    URL.revokeObjectURL(url);
  }

  async importDb(file: File): Promise<void> {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/api/import`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      let detail = `${res.status} ${res.statusText}`;
      try {
        const body = await res.json();
        if (body && typeof body.detail === 'string') detail = body.detail;
      } catch {
        // keep status text
      }
      throw new Error(`Import failed: ${detail}`);
    }
  }
}

export const importExportService = new ImportExportService();
