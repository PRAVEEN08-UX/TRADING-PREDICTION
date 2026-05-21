import { useState, useEffect } from 'react';
import { RefreshCw, TrendingUp, TrendingDown, Info, Loader2 } from 'lucide-react';
import { getBackendUrl } from '../utils/helpers';

const Signals = () => {
  const [signals, setSignals] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchSignals = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const backendUrl = getBackendUrl();
      const response = await fetch(backendUrl + '/api/live-signals');
      const data = await response.json();
      if (data.status === 'success') {
        setSignals(data.signals || []);
      } else {
        setError(data.message || 'Failed to fetch signals.');
      }
    } catch (err) {
      console.error(err);
      setError('Backend server unreachable. Make sure the server is running.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchSignals();
    // Poll every 10 seconds for new signals
    const interval = setInterval(fetchSignals, 10000);
    return () => clearInterval(interval);
  }, []);

  const getDirectionBadge = (sig) => {
    // Check key depending on format
    const dir = (sig.direction || sig.decision || 'WAIT').toUpperCase();
    if (dir === 'BUY' || dir === 'BULLISH') {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-green-500/10 text-green-500 border border-green-500/30 rounded-full text-xs font-bold font-mono tracking-wider uppercase">
          <TrendingUp size={12} />
          {dir}
        </span>
      );
    }
    if (dir === 'SELL' || dir === 'BEARISH') {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-red-500/10 text-red-500 border border-red-500/30 rounded-full text-xs font-bold font-mono tracking-wider uppercase">
          <TrendingDown size={12} />
          {dir}
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-zinc-500/10 text-zinc-500 border border-zinc-500/30 rounded-full text-xs font-bold font-mono tracking-wider uppercase">
        <Info size={12} />
        {dir}
      </span>
    );
  };

  const getConfidenceVal = (sig) => {
    if (sig.confidence !== undefined) {
      if (typeof sig.confidence === 'object') {
        return `${sig.confidence.ltf || sig.confidence.htf || 0}%`;
      }
      return `${sig.confidence}%`;
    }
    if (sig.confidence_val !== undefined) return `${sig.confidence_val}%`;
    return 'N/A';
  };

  const getRRVal = (sig) => {
    const rr = sig.rr || sig.risk_reward;
    return rr ? `${rr} R` : 'N/A';
  };

  return (
    <div className="animate-in fade-in duration-500">
      {/* Header */}
      <div className="mb-8 flex items-center justify-between border-b border-purple-300 pb-6">
        <div className="flex items-center gap-4">
          <div className="inline-flex items-center justify-center w-14 h-14 bg-purple-100 text-purple-700 rounded-xl shadow-lg border border-purple-300">
            <span className="text-2xl">📈</span>
          </div>
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-zinc-900">Trade Signals</h1>
            <p className="text-zinc-500 font-mono text-xs uppercase tracking-widest mt-1">
              Active Structural Setups
            </p>
          </div>
        </div>
        <button
          onClick={fetchSignals}
          disabled={isLoading}
          className="p-3 bg-white border border-purple-300 text-purple-700 rounded-xl hover:bg-purple-50 transition-colors shadow-sm disabled:opacity-50 flex items-center justify-center"
          title="Refresh Signals"
          id="refresh-signals-btn"
        >
          {isLoading ? (
            <Loader2 size={18} className="animate-spin" />
          ) : (
            <RefreshCw size={18} />
          )}
        </button>
      </div>

      {error && (
        <div className="mb-6 rounded-2xl border border-red-400 bg-red-500/10 px-5 py-4 text-sm text-red-700 animate-in slide-in-from-top duration-300">
          <strong>Signal Sync Failed:</strong> {error}
        </div>
      )}

      {signals.length === 0 ? (
        <div className="bg-white rounded-2xl p-12 border border-purple-300 shadow-xl min-h-[400px] flex flex-col items-center justify-center text-center">
          <div className="w-16 h-16 bg-purple-50 rounded-xl flex items-center justify-center mb-6 border border-purple-200">
            <span className="text-3xl">📭</span>
          </div>
          <h3 className="text-xl font-bold text-zinc-900 mb-2">No Active Signals</h3>
          <p className="text-zinc-500 max-w-sm">
            Execute a market scan from the **Quant Pipeline** page or upload charts for multi-timeframe analysis to generate trading signals.
          </p>
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-purple-300 shadow-xl overflow-hidden animate-in slide-in-from-bottom duration-500">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-zinc-55 border-b border-purple-100 text-zinc-600 font-mono text-xs uppercase tracking-wider">
                  <th className="py-4 px-6 font-bold">Time</th>
                  <th className="py-4 px-6 font-bold">Asset Pair</th>
                  <th className="py-4 px-6 font-bold">Setup Direction</th>
                  <th className="py-4 px-6 font-bold">Confidence</th>
                  <th className="py-4 px-6 font-bold">Risk Reward</th>
                  <th className="py-4 px-6 font-bold">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-purple-100 text-sm">
                {signals.map((sig, idx) => (
                  <tr key={sig.id || idx} className="hover:bg-purple-50/30 transition-colors">
                    <td className="py-4 px-6 font-mono text-zinc-500">
                      {sig.timestamp || 'Real-time'}
                    </td>
                    <td className="py-4 px-6 font-bold text-zinc-900">
                      {sig.pair || 'BTCUSD'}
                    </td>
                    <td className="py-4 px-6">
                      {getDirectionBadge(sig)}
                    </td>
                    <td className="py-4 px-6 font-mono font-bold text-zinc-900">
                      {getConfidenceVal(sig)}
                    </td>
                    <td className="py-4 px-6 font-mono font-bold text-purple-700">
                      {getRRVal(sig)}
                    </td>
                    <td className="py-4 px-6 text-zinc-600 max-w-xs truncate">
                      {sig.reasoning || sig.narrative || 'Scan detected structure shift'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default Signals;
