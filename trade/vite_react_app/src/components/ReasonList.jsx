import { ChevronRight } from 'lucide-react';

export default function ReasonList({ reasons }) {
  return (
    <div className="p-4 rounded-xl border border-purple-300 bg-purple-50 shadow-inner">
      <ul className="space-y-3">
        {reasons.map((reason, idx) => (
          <li key={idx} className="flex items-start gap-3 group">
            <ChevronRight size={14} className="mt-1 shrink-0 text-purple-400 group-hover:text-purple-700 transition-colors" strokeWidth={3} />
            <span className="text-xs font-mono font-medium leading-relaxed text-purple-600 group-hover:text-purple-900 transition-colors uppercase">{reason}</span>
          </li>
        ))}
        {reasons.length === 0 && (
          <li className="text-xs font-mono text-purple-400 uppercase tracking-widest">No structural factors identified.</li>
        )}
      </ul>
    </div>
  );
}
