import ReasonList from './ReasonList';
import { Target, TrendingUp, Zap, ShieldCheck } from 'lucide-react';

export default function AnalysisPanel({ result }) {
  if (!result) return null;

  const isHtfBullish = result.htf?.bias === 'bullish';
  const entryValid = result.entry?.valid;

  return (
    <div className="bg-white rounded-2xl p-6 md:p-8 border border-purple-300 shadow-2xl animate-in fade-in zoom-in duration-300 h-full flex flex-col">
      
      <div className="mb-8 border-b border-purple-300 pb-4 flex justify-between items-end">
        <div>
          <h3 className="text-xl font-bold text-zinc-900 flex items-center gap-2 tracking-wide">
            <Zap size={20} className="text-purple-500" fill="currentColor" />
            Structural Synthesis
          </h3>
          <p className="text-xs text-zinc-500 mt-2 font-mono uppercase tracking-widest">Multi-timeframe Vector Analysis</p>
        </div>
      </div>

      <div className="space-y-8">
        {/* HTF & LTF Bias Sections */}
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-8">
          <div className="space-y-4">
            <div className="flex items-center gap-3 px-1 border-b border-purple-300 pb-2">
              <TrendingUp size={16} className="text-purple-500" />
              <h4 className="text-xs font-mono font-bold text-zinc-500 uppercase tracking-widest">Macro Bias</h4>
              <span className={`ml-auto text-[10px] font-mono font-bold px-2 py-0.5 rounded border uppercase tracking-widest ${isHtfBullish ? 'bg-purple-600 text-white border-purple-600' : 'bg-purple-100 text-purple-700 border-purple-300'}`}>
                {result.htf?.bias || 'NEUTRAL'}
              </span>
            </div>
            <ReasonList 
              reasons={result.htf?.reasons || []} 
            />
          </div>

          <div className="space-y-4">
            <div className="flex items-center gap-3 px-1 border-b border-purple-300 pb-2">
              <Target size={16} className="text-purple-500" />
              <h4 className="text-xs font-mono font-bold text-zinc-500 uppercase tracking-widest">Local Bias</h4>
              <span className="ml-auto text-[10px] font-mono font-bold px-2 py-0.5 rounded border border-purple-300 bg-purple-100 text-purple-700 uppercase tracking-widest">
                {result.ltf?.bias || 'NEUTRAL'}
              </span>
            </div>
            <ReasonList 
              reasons={result.ltf?.reasons || []} 
            />
          </div>
        </div>

        {/* Market Narrative */}
        <div className="bg-purple-50 rounded-xl p-6 border border-purple-300 relative overflow-hidden">
          <div className="absolute top-0 left-0 w-1 h-full bg-purple-600"></div>
          <h4 className="text-[10px] font-mono font-bold uppercase tracking-[0.2em] mb-3 text-purple-600">System Narrative</h4>
          <p className="text-sm font-medium leading-relaxed text-zinc-800">
            {result.narrative || "No narrative generated."}
          </p>
        </div>

        {/* Entry Confirmation */}
        <div className="pt-6 border-t border-purple-300">
          <div className="flex items-center justify-between mb-4 px-1">
            <div className="flex items-center gap-3">
              <ShieldCheck size={18} className={entryValid ? 'text-purple-600' : 'text-purple-300'} />
              <h4 className="text-xs font-mono font-bold text-zinc-500 uppercase tracking-widest">Execution Protocol</h4>
            </div>
            <div className={`px-3 py-1 rounded text-[10px] font-mono font-bold uppercase tracking-widest border ${entryValid ? 'bg-purple-600 text-white border-purple-600' : 'bg-transparent text-purple-500 border-purple-300'}`}>
              {entryValid ? 'Authorized' : 'Standby'}
            </div>
          </div>
          <ReasonList 
            reasons={result.entry?.reasons || []} 
          />
        </div>
      </div>

    </div>
  );
}
