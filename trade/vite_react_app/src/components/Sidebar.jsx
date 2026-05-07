import { BarChart2, TrendingUp, Brain, Settings, MessageSquare } from 'lucide-react';
import { useState, useEffect } from 'react';

const Sidebar = ({ activePage, setActivePage }) => {
  const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem('darkMode');
    return saved ? JSON.parse(saved) : false;
  });

  // Listen for dark mode changes
  useEffect(() => {
    const interval = setInterval(() => {
      const saved = localStorage.getItem('darkMode');
      if (saved && JSON.parse(saved) !== darkMode) {
        setDarkMode(JSON.parse(saved));
      }
    }, 100);

    return () => clearInterval(interval);
  }, [darkMode]);

  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: BarChart2 },
    { id: 'signals', label: 'Signals', icon: TrendingUp },
    { id: 'chat', label: 'AI Chat', icon: MessageSquare },
    { id: 'ai_models', label: 'AI Models', icon: Brain },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  return (
    <aside className={`w-64 border-r h-screen sticky top-0 flex flex-col transition-all duration-300 ${
      darkMode 
        ? 'bg-slate-800 border-slate-700' 
        : 'bg-white border-purple-200'
    }`}>
      <div className={`p-8 border-b flex items-center gap-3 ${
        darkMode ? 'border-slate-700' : 'border-purple-100'
      }`}>
        <div className="w-8 h-8 bg-purple-600 rounded-lg flex items-center justify-center">
          <div className="w-4 h-4 bg-white rounded-sm"></div>
        </div>
        <h2 className={`text-xl font-bold tracking-tight ${
          darkMode ? 'text-white' : 'text-zinc-900'
        }`}>MMC Quant</h2>
      </div>
      
      <nav className="flex-1 p-4 space-y-2">
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = activePage === item.id;
          
          return (
            <button
              key={item.id}
              onClick={() => setActivePage(item.id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all duration-200 ${
                isActive 
                  ? 'bg-purple-600 text-white shadow-lg shadow-purple-200 translate-x-1' 
                  : darkMode
                    ? 'text-zinc-400 hover:bg-slate-700 hover:text-purple-400'
                    : 'text-zinc-500 hover:bg-purple-50 hover:text-purple-600'
              }`}
            >
              <Icon size={18} className={isActive ? 'text-white' : darkMode ? 'text-zinc-500' : 'text-zinc-400'} />
              {item.label}
            </button>
          );
        })}
      </nav>
      
      <div className={`p-6 border-t ${darkMode ? 'border-slate-700' : 'border-purple-100'}`}>
        <div className={`rounded-2xl p-4 border ${
          darkMode 
            ? 'bg-purple-900/20 border-purple-500/30' 
            : 'bg-purple-50 border-purple-100'
        }`}>
          <p className={`text-[10px] font-bold uppercase tracking-widest mb-1 ${
            darkMode ? 'text-purple-400' : 'text-purple-600'
          }`}>Account Tier</p>
          <p className={`text-sm font-bold ${
            darkMode ? 'text-white' : 'text-zinc-900'
          }`}>Pro Terminal</p>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
