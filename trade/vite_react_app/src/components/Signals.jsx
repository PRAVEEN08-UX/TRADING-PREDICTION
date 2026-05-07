const Signals = () => (
  <div className="animate-in fade-in duration-500">
    <h1 className="text-3xl font-bold tracking-tight text-zinc-900 mb-6">Trade Signals</h1>
    <div className="bg-white rounded-2xl p-8 border border-purple-300 shadow-xl min-h-[400px] flex flex-col items-center justify-center text-center">
      <div className="w-16 h-16 bg-purple-50 rounded-xl flex items-center justify-center mb-6">
        <span className="text-3xl">📈</span>
      </div>
      <h3 className="text-xl font-bold text-zinc-900 mb-2">No Active Signals</h3>
      <p className="text-zinc-500 max-w-sm">Global market scans are running. Signals will appear here when high-probability setups are detected.</p>
    </div>
  </div>
);

export default Signals;
