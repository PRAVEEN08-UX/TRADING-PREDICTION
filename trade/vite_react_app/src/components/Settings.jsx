import { useState, useEffect } from 'react';
import { Sun, Moon, Sparkles, Film, Key, Bell, Info } from 'lucide-react';

const Settings = () => {
  // Load settings from localStorage or use defaults
  const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem('darkMode');
    return saved ? JSON.parse(saved) : false;
  });

  const [uiMode, setUiMode] = useState(() => {
    return localStorage.getItem('uiMode') || 'pro';
  });

  const [animationsEnabled, setAnimationsEnabled] = useState(() => {
    const saved = localStorage.getItem('animationsEnabled');
    return saved ? JSON.parse(saved) : true;
  });

  const [apiKey, setApiKey] = useState(() => {
    return localStorage.getItem('apiKey') || '';
  });

  const [notifications, setNotifications] = useState(() => {
    const saved = localStorage.getItem('notifications');
    return saved ? JSON.parse(saved) : false;
  });

  const [showSaveNotification, setShowSaveNotification] = useState(false);

  // Apply dark mode to document
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
      document.body.style.backgroundColor = '#0f172a';
    } else {
      document.documentElement.classList.remove('dark');
      document.body.style.backgroundColor = '#fafafa';
    }
    localStorage.setItem('darkMode', JSON.stringify(darkMode));
    showSaveToast();
  }, [darkMode]);

  // Save UI mode
  useEffect(() => {
    localStorage.setItem('uiMode', uiMode);
    // Apply UI mode class to body for global styling
    document.body.setAttribute('data-ui-mode', uiMode);
    showSaveToast();
  }, [uiMode]);

  // Save animations preference
  useEffect(() => {
    localStorage.setItem('animationsEnabled', JSON.stringify(animationsEnabled));
    // Apply animations class to body
    if (animationsEnabled) {
      document.body.classList.remove('no-animations');
    } else {
      document.body.classList.add('no-animations');
    }
    showSaveToast();
  }, [animationsEnabled]);

  // Save API key
  useEffect(() => {
    if (apiKey) {
      localStorage.setItem('apiKey', apiKey);
    }
  }, [apiKey]);

  // Save notifications preference
  useEffect(() => {
    localStorage.setItem('notifications', JSON.stringify(notifications));
    showSaveToast();
  }, [notifications]);

  const showSaveToast = () => {
    setShowSaveNotification(true);
    setTimeout(() => setShowSaveNotification(false), 2000);
  };

  const handleApiKeyChange = (e) => {
    setApiKey(e.target.value);
  };

  const clearApiKey = () => {
    setApiKey('');
    localStorage.removeItem('apiKey');
  };

  return (
    <div className={`${animationsEnabled ? 'animate-in fade-in duration-500' : ''} ${darkMode ? 'dark' : ''}`}>
      <div className={`min-h-screen ${darkMode ? 'bg-slate-900' : 'bg-zinc-50'} transition-colors duration-300`}>
        
        {/* Save Notification Toast */}
        {showSaveNotification && (
          <div className={`fixed top-4 right-4 z-50 px-6 py-3 rounded-lg shadow-lg flex items-center gap-2 ${
            animationsEnabled ? 'animate-in slide-in-from-top duration-300' : ''
          } ${darkMode ? 'bg-green-600 text-white' : 'bg-green-500 text-white'}`}>
            <span className="text-lg">✓</span>
            <span className="font-semibold">Settings saved!</span>
          </div>
        )}

        <h1 className={`text-3xl font-bold tracking-tight mb-6 ${darkMode ? 'text-white' : 'text-zinc-900'}`}>
          ⚙️ Settings & Preferences
        </h1>
        
        <div className="space-y-6 max-w-4xl">
          
          {/* Theme Settings Card */}
          <div className={`rounded-2xl p-8 border shadow-xl transition-all duration-300 ${
            uiMode === 'pro' ? 'pro-glow pro-border' : ''
          } ${darkMode ? 'bg-slate-800 border-purple-500/30' : 'bg-white border-purple-300'}`}>
            <div className="flex items-center gap-3 mb-6">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                darkMode ? 'bg-purple-600/20' : 'bg-purple-100'
              }`}>
                <span className="text-2xl">🎨</span>
              </div>
              <div>
                <h2 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-zinc-900'} ${
                  uiMode === 'pro' ? 'pro-text-glow' : ''
                }`}>Appearance</h2>
                <p className={`text-sm ${darkMode ? 'text-zinc-400' : 'text-zinc-500'}`}>Customize your visual experience</p>
              </div>
            </div>
            
            <div className="space-y-6">
              {/* Dark Mode Toggle */}
              <div className={`flex items-center justify-between py-4 border-b ${darkMode ? 'border-slate-700' : 'border-purple-100'}`}>
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                    darkMode ? 'bg-slate-700' : 'bg-zinc-100'
                  }`}>
                    {darkMode ? <Moon size={20} className="text-purple-400" /> : <Sun size={20} className="text-yellow-500" />}
                  </div>
                  <div>
                    <h4 className={`font-bold ${darkMode ? 'text-white' : 'text-zinc-900'}`}>Dark Mode</h4>
                    <p className={`text-sm ${darkMode ? 'text-zinc-400' : 'text-zinc-500'}`}>
                      {darkMode ? 'Dark theme active' : 'Light theme active'}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setDarkMode(!darkMode)}
                  className={`w-14 h-7 rounded-full relative transition-all duration-300 ${
                    darkMode ? 'bg-purple-600' : 'bg-zinc-300'
                  } ${uiMode === 'pro' ? 'pro-hover' : ''}`}
                  aria-label="Toggle dark mode"
                >
                  <div
                    className={`absolute top-1 w-5 h-5 bg-white rounded-full transition-all duration-300 shadow-md ${
                      darkMode ? 'right-1' : 'left-1'
                    }`}
                  ></div>
                </button>
              </div>

              {/* UI Mode Dropdown */}
              <div className={`flex items-center justify-between py-4 border-b ${darkMode ? 'border-slate-700' : 'border-purple-100'}`}>
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                    darkMode ? 'bg-slate-700' : 'bg-zinc-100'
                  }`}>
                    <Sparkles size={20} className={uiMode === 'pro' ? 'text-purple-500' : 'text-zinc-500'} />
                  </div>
                  <div>
                    <h4 className={`font-bold ${darkMode ? 'text-white' : 'text-zinc-900'}`}>UI Mode</h4>
                    <p className={`text-sm ${darkMode ? 'text-zinc-400' : 'text-zinc-500'}`}>
                      {uiMode === 'pro' ? 'Pro mode with glowing effects & advanced outputs' : 'Clean minimal interface'}
                    </p>
                  </div>
                </div>
                <select
                  value={uiMode}
                  onChange={(e) => setUiMode(e.target.value)}
                  className={`px-4 py-2 rounded-lg border-2 font-semibold cursor-pointer transition-all ${
                    darkMode
                      ? 'bg-slate-700 border-purple-500 text-white hover:bg-slate-600'
                      : 'bg-white border-purple-300 text-zinc-900 hover:border-purple-400'
                  } ${uiMode === 'pro' ? 'pro-hover' : ''} focus:outline-none focus:ring-2 focus:ring-purple-500/50`}
                  aria-label="Select UI mode"
                >
                  <option value="minimal">Minimal Mode</option>
                  <option value="pro">Pro Trading Mode</option>
                </select>
              </div>

              {/* Animation Control */}
              <div className={`flex items-center justify-between py-4`}>
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                    darkMode ? 'bg-slate-700' : 'bg-zinc-100'
                  }`}>
                    <Film size={20} className={animationsEnabled ? 'text-purple-500' : 'text-zinc-500'} />
                  </div>
                  <div>
                    <h4 className={`font-bold ${darkMode ? 'text-white' : 'text-zinc-900'}`}>Animations</h4>
                    <p className={`text-sm ${darkMode ? 'text-zinc-400' : 'text-zinc-500'}`}>
                      {animationsEnabled ? 'Smooth transitions enabled' : 'Animations disabled'}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setAnimationsEnabled(!animationsEnabled)}
                  className={`w-14 h-7 rounded-full relative transition-all duration-300 ${
                    animationsEnabled ? 'bg-purple-600' : 'bg-zinc-300'
                  } ${uiMode === 'pro' ? 'pro-hover' : ''}`}
                  aria-label="Toggle animations"
                >
                  <div
                    className={`absolute top-1 w-5 h-5 bg-white rounded-full transition-all duration-300 shadow-md ${
                      animationsEnabled ? 'right-1' : 'left-1'
                    }`}
                  ></div>
                </button>
              </div>
            </div>
          </div>

          {/* API Configuration Card */}
          <div className={`rounded-2xl p-8 border shadow-xl transition-all duration-300 ${
            uiMode === 'pro' ? 'pro-glow pro-border' : ''
          } ${darkMode ? 'bg-slate-800 border-purple-500/30' : 'bg-white border-purple-300'}`}>
            <div className="flex items-center gap-3 mb-6">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                darkMode ? 'bg-purple-600/20' : 'bg-purple-100'
              }`}>
                <Key size={24} className="text-purple-600" />
              </div>
              <div>
                <h2 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-zinc-900'} ${
                  uiMode === 'pro' ? 'pro-text-glow' : ''
                }`}>API Configuration</h2>
                <p className={`text-sm ${darkMode ? 'text-zinc-400' : 'text-zinc-500'}`}>Manage your API credentials</p>
              </div>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className={`block text-sm font-semibold mb-2 ${darkMode ? 'text-zinc-300' : 'text-zinc-700'}`}>
                  OpenAI API Key
                </label>
                <div className="flex gap-3">
                  <input
                    type="password"
                    value={apiKey}
                    onChange={handleApiKeyChange}
                    placeholder="sk-..."
                    className={`flex-1 px-4 py-3 rounded-lg border-2 font-mono text-sm transition-all ${
                      darkMode
                        ? 'bg-slate-700 border-slate-600 text-white placeholder-zinc-500 focus:border-purple-500'
                        : 'bg-white border-zinc-300 text-zinc-900 placeholder-zinc-400 focus:border-purple-400'
                    } focus:outline-none focus:ring-2 focus:ring-purple-500/20`}
                  />
                  {apiKey && (
                    <button
                      onClick={clearApiKey}
                      className={`px-4 py-3 rounded-lg font-semibold transition-all ${
                        darkMode
                          ? 'bg-red-600 hover:bg-red-700 text-white'
                          : 'bg-red-500 hover:bg-red-600 text-white'
                      } ${uiMode === 'pro' ? 'pro-hover' : ''}`}
                    >
                      Clear
                    </button>
                  )}
                </div>
                {apiKey && (
                  <p className={`text-xs mt-2 flex items-center gap-1 ${darkMode ? 'text-green-400' : 'text-green-600'}`}>
                    <span>✓</span> API key saved securely in browser storage
                  </p>
                )}
              </div>
            </div>
          </div>

          {/* Notifications Card */}
          <div className={`rounded-2xl p-8 border shadow-xl transition-all duration-300 ${
            uiMode === 'pro' ? 'pro-glow pro-border' : ''
          } ${darkMode ? 'bg-slate-800 border-purple-500/30' : 'bg-white border-purple-300'}`}>
            <div className="flex items-center gap-3 mb-6">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                darkMode ? 'bg-purple-600/20' : 'bg-purple-100'
              }`}>
                <Bell size={24} className="text-purple-600" />
              </div>
              <div>
                <h2 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-zinc-900'} ${
                  uiMode === 'pro' ? 'pro-text-glow' : ''
                }`}>Notifications</h2>
                <p className={`text-sm ${darkMode ? 'text-zinc-400' : 'text-zinc-500'}`}>Manage alert preferences</p>
              </div>
            </div>
            
            <div className="space-y-6">
              <div className={`flex items-center justify-between py-4`}>
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                    darkMode ? 'bg-slate-700' : 'bg-zinc-100'
                  }`}>
                    <span className="text-xl">📢</span>
                  </div>
                  <div>
                    <h4 className={`font-bold ${darkMode ? 'text-white' : 'text-zinc-900'}`}>Push Notifications</h4>
                    <p className={`text-sm ${darkMode ? 'text-zinc-400' : 'text-zinc-500'}`}>
                      Receive alerts when high-confidence signals are detected
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setNotifications(!notifications)}
                  className={`w-14 h-7 rounded-full relative transition-all duration-300 ${
                    notifications ? 'bg-purple-600' : 'bg-zinc-300'
                  } ${uiMode === 'pro' ? 'pro-hover' : ''}`}
                  aria-label="Toggle notifications"
                >
                  <div
                    className={`absolute top-1 w-5 h-5 bg-white rounded-full transition-all duration-300 shadow-md ${
                      notifications ? 'right-1' : 'left-1'
                    }`}
                  ></div>
                </button>
              </div>
            </div>
          </div>

          {/* Info Card */}
          <div className={`rounded-2xl p-6 border transition-all duration-300 ${
            darkMode 
              ? 'bg-purple-900/20 border-purple-500/30' 
              : 'bg-purple-50 border-purple-200'
          } ${uiMode === 'pro' ? 'pro-glow' : ''}`}>
            <div className="flex items-start gap-3">
              <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                darkMode ? 'bg-purple-600/20' : 'bg-purple-200'
              }`}>
                <Info size={20} className="text-purple-600" />
              </div>
              <div>
                <h4 className={`font-semibold mb-1 ${darkMode ? 'text-purple-300' : 'text-purple-900'}`}>
                  Settings Auto-Save
                </h4>
                <p className={`text-sm ${darkMode ? 'text-purple-200/70' : 'text-purple-700'}`}>
                  All your preferences are automatically saved to browser storage and will persist across sessions. Changes apply instantly without page reload.
                </p>
              </div>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};

export default Settings;
