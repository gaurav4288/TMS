import { Brain } from 'lucide-react';

export default function FullScreenLoader({ title = 'Loading…', subtitle = 'Please wait' }) {
  return (
    <div className="absolute inset-0 z-30 flex items-center justify-center">
      {/* backdrop */}
      <div className="absolute inset-0 bg-black/20 backdrop-blur-sm" />

      {/* card */}
      <div
        className="relative bg-white/90 backdrop-blur-md
                      rounded-2xl shadow-2xl
                      px-10 py-8
                      flex flex-col items-center gap-4
                      animate-in fade-in zoom-in duration-300">
        <div className="relative">
          <Brain size={40} className="text-indigo-600 animate-pulse" />
          <div className="absolute inset-0 rounded-full border-2 border-indigo-300 animate-ping" />
        </div>

        <div className="text-center space-y-1">
          <p className="text-sm font-semibold text-slate-800">{title}</p>
          <p className="text-xs text-slate-500">{subtitle}</p>
        </div>
      </div>
    </div>
  );
}
