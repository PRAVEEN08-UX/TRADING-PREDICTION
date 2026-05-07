import ChartView from './ChartView';

export default function ResultCard({ result }) {
  if (!result) return null;

  return (
    <div className="bg-white rounded-2xl p-6 border border-slate-100 shadow-sm mt-6 animate-in fade-in zoom-in duration-300">

      <h3 className="text-lg font-bold text-slate-800 mb-4 text-center">Analysis Results</h3>

      {/* Numerical Scores */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-emerald-50 rounded-xl p-4 text-center border border-emerald-100">
          <p className="text-emerald-600 text-xs font-bold uppercase tracking-wider mb-1">Bullish Strength</p>
          <p className="text-3xl font-extrabold text-emerald-500">{result.bullish}%</p>
        </div>
        <div className="bg-rose-50 rounded-xl p-4 text-center border border-rose-100">
          <p className="text-rose-600 text-xs font-bold uppercase tracking-wider mb-1">Bearish Strength</p>
          <p className="text-3xl font-extrabold text-rose-500">{result.bearish}%</p>
        </div>
      </div>

      {/* Visual Chart Comparison */}
      <div className="bg-slate-50 rounded-xl p-4 border border-slate-100">
        <ChartView bullish={result.bullish} bearish={result.bearish} />
      </div>

    </div>
  );
}
