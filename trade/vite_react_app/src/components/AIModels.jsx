const AIModels = () => (
  <div className="animate-in fade-in duration-500">
    <h1 className="text-3xl font-bold tracking-tight text-zinc-900 mb-6">AI Architecture</h1>
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div className="bg-white rounded-2xl p-6 border border-purple-300 shadow-lg">
        <h3 className="font-bold text-lg mb-4">MMC Vision Engine v2</h3>
        <p className="text-zinc-500 text-sm mb-4">Neural network optimized for OHLC reconstruction from low-resolution chart data.</p>
        <div className="bg-green-50 text-green-700 text-xs font-bold px-3 py-1 rounded-full inline-block">Online</div>
      </div>
      <div className="bg-white rounded-2xl p-6 border border-purple-300 shadow-lg opacity-50">
        <h3 className="font-bold text-lg mb-4">Sentiment Nexus (Beta)</h3>
        <p className="text-zinc-500 text-sm mb-4">Real-time aggregate sentiment analysis from institutional order flow data.</p>
        <div className="bg-zinc-100 text-zinc-500 text-xs font-bold px-3 py-1 rounded-full inline-block">Under Construction</div>
      </div>
    </div>
  </div>
);

export default AIModels;
