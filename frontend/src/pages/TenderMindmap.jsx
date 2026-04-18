import { Link, useParams } from 'react-router-dom';
import { Brain, ArrowLeft, Sparkles, Maximize2, Minimize2 } from 'lucide-react';
import { useState } from 'react';

import { useGenerateMindMap, useGetTenderDetailById } from '@/hooks/useTender';
import D3Mindmap from '@/components/tms/D3Mindmap';
import { normalizeMindmap } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import FullScreenLoader from '@/components/dashboard/FullScreenLoader';

export default function TenderMindmap() {
  const { id } = useParams();
  const { data: tender, isLoading, refetch } = useGetTenderDetailById(id);
  const { mutate: generateMindmap, isPending: isGeneratingMindmap } = useGenerateMindMap();
  const [isFullscreen, setIsFullscreen] = useState(false);

  const handleGenerateMindmap = () => {
    generateMindmap(
      { id },
      {
        onSuccess: () => {
          refetch();
        }
      }
    );
  };

  const toggleFullscreen = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen();
      setIsFullscreen(true);
    } else {
      document.exitFullscreen();
      setIsFullscreen(false);
    }
  };

  if (isLoading) {
    return (
      <div className="h-screen w-screen bg-slate-900">
        <FullScreenLoader title="Loading Mindmap" subtitle="Fetching tender data..." />
      </div>
    );
  }

  if (!tender || !tender.mindmap_json) {
    return (
      <div className="h-screen w-screen flex items-center justify-center bg-slate-900 text-white">
        <div className="text-center space-y-4">
          <div className="w-16 h-16 mx-auto bg-slate-800 rounded-2xl flex items-center justify-center">
            <Brain size={32} className="text-slate-400" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-white">Mindmap not available</h2>
            <p className="text-slate-400 mt-1">Generate a mindmap to visualize this tender</p>
          </div>
          
          <div className="flex gap-3 justify-center pt-4">
            <Button
              onClick={handleGenerateMindmap}
              disabled={isGeneratingMindmap}
              className="bg-indigo-500 hover:bg-indigo-600 text-white gap-2">
              <Sparkles size={16} />
              Generate Mindmap
            </Button>
            
            <Link to={`/frontend/tender/tender-detail/${id}`}>
              <Button variant="outline" className="border-slate-700 text-slate-300 hover:bg-slate-800 gap-2">
                <ArrowLeft size={16} />
                Back to Tender
              </Button>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="relative h-screen w-screen overflow-hidden bg-slate-900">
      {/* HEADER - Glassmorphism style */}
      <div className="absolute top-4 left-4 right-4 z-20 flex items-center justify-between">
        <div className="flex items-center gap-4 bg-slate-800/80 backdrop-blur-xl border border-slate-700/50 rounded-2xl px-4 py-3 shadow-2xl">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl flex items-center justify-center shadow-lg">
              <Brain size={20} className="text-white" />
            </div>
            <div className="min-w-0 max-w-md">
              <h1 className="text-sm font-semibold text-white truncate">{tender.title}</h1>
              <p className="text-xs text-slate-400">Tender Mindmap • {tender.mindmap_json?.length || 0} sections</p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            onClick={toggleFullscreen}
            variant="ghost"
            size="icon"
            className="bg-slate-800/80 backdrop-blur-xl border border-slate-700/50 text-slate-300 hover:text-white hover:bg-slate-700">
            {isFullscreen ? <Minimize2 size={18} /> : <Maximize2 size={18} />}
          </Button>
          
          <Button
            onClick={handleGenerateMindmap}
            disabled={isGeneratingMindmap}
            className="bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white font-medium shadow-lg shadow-indigo-500/25 disabled:opacity-50 gap-2">
            <Sparkles size={16} />
            {isGeneratingMindmap ? 'Generating...' : 'Regenerate'}
          </Button>
          
          <Link to={`/frontend/tender/tender-detail/${id}`}>
            <Button
              variant="ghost"
              className="bg-slate-800/80 backdrop-blur-xl border border-slate-700/50 text-slate-300 hover:text-white hover:bg-slate-700 gap-2">
              <ArrowLeft size={16} />
              Back
            </Button>
          </Link>
        </div>
      </div>

      {/* MAIN CANVAS */}
      <div className="absolute inset-0">
        <D3Mindmap data={normalizeMindmap(tender.mindmap_json[0])} />
        
        {/* Overlay loader */}
        {isGeneratingMindmap && (
          <div className="absolute inset-0 bg-slate-900/80 backdrop-blur-sm z-30">
            <FullScreenLoader
              title="Generating Mindmap"
              subtitle="AI is analyzing and structuring tender data..."
            />
          </div>
        )}
      </div>

      {/* FLOATING CONTROLS HELP */}
      <div className="absolute bottom-6 left-6 z-20 bg-slate-800/60 backdrop-blur-md border border-slate-700/30 rounded-xl px-4 py-2 text-xs text-slate-400">
        <span className="font-medium text-slate-300">Tip:</span> Click nodes to expand/collapse • Scroll to zoom • Drag to pan
      </div>
    </div>
  );
}