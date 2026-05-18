import { useState, useEffect } from 'react';
import UploadBox from './UploadBox';
import AnalysisPanel from './AnalysisPanel';
import { analyzeImage } from '../utils/analysis';
import { LineChart, Zap } from 'lucide-react';

const Dashboard = () => {
  const [images, setImages] = useState({
    '1W': null,
    '1D': null,
    '4H': null,
    '1H': null,
    '15M': null,
    '1M': null
  });

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [result, setResult] = useState(null);
  const [isScanning, setIsScanning] = useState(false);
  const [scanResult, setScanResult] = useState(null);
  const [backendOnline, setBackendOnline] = useState(null);
  const [backendMessage, setBackendMessage] = useState('Checking backend connection...');
  const [pageError, setPageError] = useState('');

  const handleImageUpload = (tf, file) => {
    setImages(prev => ({ ...prev, [tf]: file }));
  };

  // ─── BACKEND URL CONFIG ───────────────────────────────────────────────────────
  const BACKEND_URL = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
      ? ''
      : (window.MMC_BACKEND_URL || 'https://mmc-trade-api.onrender.com'); // Put your Render URL here
  // ──────────────────────────────────────────────────────────────────────────────

  useEffect(() => {
    const checkBackend = async () => {
      try {
        const response = await fetch(BACKEND_URL + '/api/status');
        const data = await response.json();
        if (response.ok && data.status === 'ok') {
          setBackendOnline(true);
          setBackendMessage(`Backend connected to ${BACKEND_URL || 'localhost'}`);
        } else {
          setBackendOnline(false);
          setBackendMessage(data.message || 'Backend is reachable but returned an error.');
        }
      } catch (error) {
        console.error('Backend status check failed:', error);
        setBackendOnline(false);
        setBackendMessage(`Backend unreachable. Ensure server is running at ${BACKEND_URL || 'localhost:5000'}`);
      }
    };

    checkBackend();
  }, []);

  const handleRunScan = async () => {
    setPageError('');
    setIsScanning(true);
    setScanResult(null);
    try {
      const response = await fetch(BACKEND_URL + '/api/run_analysis', { method: 'POST' });
      const data = await response.json();
      if (data.status === 'success') {
        setScanResult(data);
      } else {
        setPageError(`Scan Error: ${data.message}`);
      }
    } catch (error) {
      console.error('Scan failed:', error);
      setPageError(`Failed to connect to backend for live scan. Ensure server is running at ${BACKEND_URL || 'localhost:5000'}`);
      setBackendOnline(false);
      setBackendMessage(`Backend unreachable. Ensure server is running at ${BACKEND_URL || 'localhost:5000'}`);
    } finally {
      setIsScanning(false);
    }
  };

  const handleAnalyzeClick = async () => {
    const uploadedCount = Object.values(images).filter(img => img !== null).length;
    if (uploadedCount < 2) {
      setPageError('Please upload at least 2 different timeframe charts (e.g., 4H and 15M).');
      return;
    }

    setPageError('');
    setIsAnalyzing(true);
    setResult(null);

    try {
      const data = await analyzeImage(images);
      if (data.status === 'error') {
        setPageError(`Analysis Error: ${data.message}`);
      } else {
        setResult(data);
      }
    } catch (error) {
      console.error('Analysis failed:', error);
      setPageError(`Failed to analyze images. Please check backend connection at ${BACKEND_URL || 'localhost:5000'}`);
      setBackendOnline(false);
      setBackendMessage(`Backend unreachable. Ensure server is running at ${BACKEND_URL || 'localhost:5000'}`);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const timeframeSlot = (tf, label) => (
    <div className="flex flex-col gap-2">
      <div className="flex justify-between items-center px-1">
        <label className="text-[10px] font-bold uppercase tracking-widest text-zinc-500">{label}</label>
        <span className="text-[10px] font-mono font-bold px-2 py-0.5 bg-purple-50 text-purple-700 rounded border border-purple-300">{tf}</span>
      </div>
      <UploadBox 
        onUploadReady={(file) => handleImageUpload(tf, file)} 
        disabled={isAnalyzing} 
      />
    </div>
  );

  return (
    <div className="animate-in fade-in duration-500">
      {backendOnline === false && (
        <div className="mb-6 rounded-2xl border border-red-400 bg-red-500/10 px-5 py-4 text-sm text-red-700">
          <strong>Backend connection failed:</strong> {backendMessage}
          <div className="mt-1 text-xs text-red-600">Ensure the backend server is running and accessible at <code>{BACKEND_URL || 'http://localhost:5000'}</code>.</div>
        </div>
      )}
      {backendOnline === true && (
        <div className="mb-6 rounded-2xl border border-green-400 bg-green-500/10 px-5 py-4 text-sm text-green-700">
          Backend is online: {backendMessage}
        </div>
      )}
      {pageError && (
        <div className="mb-6 rounded-2xl border border-orange-400 bg-orange-500/10 px-5 py-4 text-sm text-orange-700">
          {pageError}
        </div>
      )}
      <div className="mb-12 flex items-center gap-5 border-b border-purple-300 pb-8">
        <div className="inline-flex items-center justify-center w-14 h-14 bg-purple-100 text-purple-700 rounded-xl shadow-lg border border-purple-300">
          <LineChart size={24} strokeWidth={2} />
        </div>
        <div className="flex flex-col md:flex-row md:items-center gap-4 ml-auto">
          <div className="flex flex-col items-end">
            <h1 className="text-3xl font-bold tracking-tight text-zinc-900">
              Quant Pipeline
            </h1>
            <p className="text-zinc-500 font-mono text-xs uppercase tracking-widest mt-2 text-right">
              Multi-timeframe Synthesis Engine
            </p>
          </div>
          <button 
            onClick={handleRunScan}
            disabled={isScanning}
            className="px-6 py-3 bg-white border border-purple-300 text-purple-700 rounded-xl font-bold text-xs uppercase tracking-widest hover:bg-purple-50 transition-all flex items-center gap-2 shadow-sm disabled:opacity-50"
          >
            {isScanning ? (
              <div className="w-4 h-4 border-2 border-purple-300 border-t-purple-600 rounded-full animate-spin" />
            ) : (
              <Zap size={14} fill="currentColor" />
            )}
            Live Market Scan
          </button>
        </div>
      </div>

      {scanResult && (
        <div className="mb-10 bg-zinc-900 text-white rounded-2xl p-6 border border-zinc-800 shadow-2xl animate-in slide-in-from-top duration-500">
          <div className="flex items-center justify-between mb-6 border-b border-zinc-800 pb-4">
            <div className="flex items-center gap-3">
              <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
              <h3 className="text-sm font-bold uppercase tracking-widest">Backtest Insights</h3>
            </div>
            <button onClick={() => setScanResult(null)} className="text-zinc-500 hover:text-white">✕</button>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <div className="space-y-1">
              <p className="text-[10px] text-zinc-500 uppercase tracking-widest">Win Rate</p>
              <p className="text-2xl font-bold text-green-400">{scanResult.backtest.win_rate}%</p>
            </div>
            <div className="space-y-1">
              <p className="text-[10px] text-zinc-500 uppercase tracking-widest">Total PnL</p>
              <p className="text-2xl font-bold text-purple-400">+{scanResult.backtest.total_pnl} R</p>
            </div>
            <div className="space-y-1">
              <p className="text-[10px] text-zinc-500 uppercase tracking-widest">Total Trades</p>
              <p className="text-2xl font-bold">{scanResult.backtest.total_trades}</p>
            </div>
            <div className="space-y-1">
              <p className="text-[10px] text-zinc-500 uppercase tracking-widest">HTF Bias</p>
              <p className="text-2xl font-bold uppercase">{scanResult.stats.htf_direction}</p>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
        <div className="lg:col-span-6 flex flex-col gap-6">
          <div className="bg-white rounded-2xl p-6 md:p-8 border border-purple-300 shadow-2xl">
            <div className="flex items-center justify-between mb-8 pb-4 border-b border-purple-300">
              <h3 className="text-lg font-medium text-zinc-900 flex items-center gap-3 tracking-wide">
                <span className="flex items-center justify-center w-6 h-6 bg-purple-600 text-white text-xs font-bold rounded-sm">1</span>
                Input Vectors
              </h3>
              <div className="flex items-center gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-purple-600 animate-pulse"></div>
                <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-widest">System Ready</span>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-8">
              <div className="sm:col-span-2 border-b border-purple-300 pb-2 mb-2">
                <span className="text-[10px] font-mono text-zinc-600 uppercase tracking-[0.2em]">Macro Context</span>
              </div>
              {timeframeSlot("1W", "Weekly")}
              {timeframeSlot("1D", "Daily")}

              <div className="sm:col-span-2 border-b border-purple-300 pb-2 mb-2 mt-4">
                <span className="text-[10px] font-mono text-zinc-600 uppercase tracking-[0.2em]">Intermediate Bias</span>
              </div>
              {timeframeSlot("4H", "4-Hour")}
              {timeframeSlot("1H", "1-Hour")}

              <div className="sm:col-span-2 border-b border-purple-300 pb-2 mb-2 mt-4">
                <span className="text-[10px] font-mono text-zinc-600 uppercase tracking-[0.2em]">Execution Entry</span>
              </div>
              {timeframeSlot("15M", "15-Min")}
              {timeframeSlot("1M", "1-Min")}
            </div>

            <button 
              onClick={handleAnalyzeClick} 
              disabled={isAnalyzing}
              className="w-full mt-10 bg-purple-600 hover:bg-purple-700 disabled:bg-purple-100 disabled:text-purple-400 disabled:border-purple-200 border border-transparent text-white font-semibold py-4 rounded-xl transition-all active:scale-[0.99] flex items-center justify-center gap-3 text-sm uppercase tracking-widest group"
            >
              {isAnalyzing ? (
                <>
                  <div className="w-4 h-4 border-2 border-purple-300 border-t-white rounded-full animate-spin" />
                  Synthesizing...
                </>
              ) : (
                <>Run Logic Engine</>
              )}
            </button>
          </div>
        </div>

        <div className="lg:col-span-6 sticky top-10">
          {!result && !isAnalyzing && (
            <div className="bg-white rounded-2xl p-10 border border-purple-300 border-dashed h-full flex flex-col items-center justify-center text-zinc-600 text-center min-h-[600px]">
              <div className="w-16 h-16 bg-purple-50 rounded-xl border border-purple-300 flex items-center justify-center mb-6">
                <LineChart size={24} className="opacity-40 text-purple-500" />
              </div>
              <h4 className="text-zinc-900 font-medium text-lg mb-2 tracking-wide">Awaiting Data</h4>
              <p className="text-sm text-zinc-500 max-w-xs leading-relaxed">Provide at least two timeframe vectors to initiate structural analysis.</p>
            </div>
          )}

          {isAnalyzing && (
            <div className="bg-white rounded-2xl p-10 border border-purple-300 h-full flex flex-col items-center justify-center text-zinc-900 gap-8 min-h-[600px]">
              <div className="relative">
                <div className="w-16 h-16 border-2 border-purple-200 border-t-purple-600 rounded-full animate-spin"></div>
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="w-8 h-8 border-2 border-purple-200 border-b-purple-400 rounded-full animate-spin-reverse"></div>
                </div>
              </div>
              <div className="text-center">
                <p className="text-lg font-medium tracking-wide mb-2 uppercase">Processing Tensor</p>
                <p className="text-zinc-500 text-xs font-mono uppercase tracking-widest animate-pulse">Running OHLC Reconstruction...</p>
              </div>
            </div>
          )}

          {result && <AnalysisPanel result={result} />}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
