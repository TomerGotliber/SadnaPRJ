
"use client";

import dynamic from 'next/dynamic';
import { Loader2 } from 'lucide-react';

const ConcordationSystem = dynamic(() => import('./ui').then(mod => mod.default), {
  ssr: false,
  loading: () => (
      <div className="flex items-center justify-center min-h-screen bg-background">
        <Loader2 className="h-12 w-12 animate-spin text-primary" />
        <p className="ml-4 text-lg">Loading System...</p>
      </div>
  ),
});

export default function Page() {
  return <ConcordationSystem />;
}
