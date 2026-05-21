import { useState, useRef, useEffect } from 'react';
import { MessageSquare, Send, Loader2, AlertCircle } from 'lucide-react';
import { getBackendUrl } from '../utils/helpers';

const Chat = () => {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! I\'m your MMC Trading Assistant. I can help you analyze market structure, identify high-probability setups, and provide insights on Smart Money Concepts. How can I assist you today?',
      timestamp: new Date()
    }
  ]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState(null);
  const messagesEndRef = useRef(null);
  const abortControllerRef = useRef(null);

  // Auto-scroll to bottom when messages change
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async () => {
    if (!input.trim() || isStreaming) return;

    const userMessage = input.trim();
    setInput('');
    setError(null);

    // Add user message
    const newUserMessage = {
      role: 'user',
      content: userMessage,
      timestamp: new Date()
    };
    setMessages(prev => [...prev, newUserMessage]);

    // Add placeholder for AI response
    const aiMessageId = Date.now();
    setMessages(prev => [...prev, {
      id: aiMessageId,
      role: 'assistant',
      content: '',
      isStreaming: true,
      timestamp: new Date()
    }]);

    setIsStreaming(true);

    try {
      // Create abort controller for this request
      abortControllerRef.current = new AbortController();

      const backendUrl = getBackendUrl();
      const response = await fetch(backendUrl + '/api/chat/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: userMessage }),
        signal: abortControllerRef.current.signal
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let accumulatedContent = '';

      while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            
            if (data === '[DONE]') {
              // Stream complete
              setMessages(prev => prev.map(msg => 
                msg.id === aiMessageId 
                  ? { ...msg, isStreaming: false }
                  : msg
              ));
              setIsStreaming(false);
              return;
            }

            // Append chunk to accumulated content
            accumulatedContent += data;

            // Update the message with accumulated content
            setMessages(prev => prev.map(msg => 
              msg.id === aiMessageId 
                ? { ...msg, content: accumulatedContent }
                : msg
            ));
          }
        }
      }

      setIsStreaming(false);

    } catch (err) {
      if (err.name === 'AbortError') {
        console.log('Request aborted');
      } else {
        console.error('Streaming error:', err);
        setError('Failed to get response. Please try again.');
        
        // Remove the placeholder message on error
        setMessages(prev => prev.filter(msg => msg.id !== aiMessageId));
      }
      setIsStreaming(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const formatTime = (date) => {
    return date.toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  return (
    <div className="animate-in fade-in duration-500 h-full flex flex-col">
      {/* Header */}
      <div className="mb-6 flex items-center gap-4 border-b border-purple-300 pb-6">
        <div className="inline-flex items-center justify-center w-14 h-14 bg-purple-100 text-purple-700 rounded-xl shadow-lg border border-purple-300">
          <MessageSquare size={24} strokeWidth={2} />
        </div>
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-zinc-900">
            AI Trading Assistant
          </h1>
          <p className="text-zinc-500 font-mono text-xs uppercase tracking-widest mt-1">
            Real-time Market Intelligence
          </p>
        </div>
      </div>

      {/* Chat Container */}
      <div className="flex-1 bg-white rounded-2xl border border-purple-300 shadow-2xl flex flex-col overflow-hidden">
        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.map((message, index) => (
            <div
              key={index}
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'} animate-in slide-in-from-bottom duration-300`}
            >
              <div
                className={`max-w-[80%] rounded-2xl px-5 py-3 ${
                  message.role === 'user'
                    ? 'bg-purple-600 text-white'
                    : 'bg-zinc-100 text-zinc-900 border border-zinc-200'
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className="flex-1">
                    <p className="text-sm leading-relaxed whitespace-pre-wrap">
                      {message.content}
                      {message.isStreaming && (
                        <span className="inline-block w-2 h-4 ml-1 bg-current animate-pulse"></span>
                      )}
                    </p>
                    <p className={`text-[10px] mt-2 ${
                      message.role === 'user' ? 'text-purple-200' : 'text-zinc-500'
                    }`}>
                      {formatTime(message.timestamp)}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          ))}

          {/* Typing Indicator */}
          {isStreaming && messages[messages.length - 1]?.content === '' && (
            <div className="flex justify-start animate-in slide-in-from-bottom duration-300">
              <div className="bg-zinc-100 border border-zinc-200 rounded-2xl px-5 py-3">
                <div className="flex items-center gap-2">
                  <Loader2 size={16} className="animate-spin text-purple-600" />
                  <span className="text-sm text-zinc-600">AI is thinking...</span>
                </div>
              </div>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div className="flex justify-center animate-in slide-in-from-bottom duration-300">
              <div className="bg-red-50 border border-red-200 rounded-2xl px-5 py-3 flex items-center gap-3 max-w-md">
                <AlertCircle size={20} className="text-red-600 flex-shrink-0" />
                <p className="text-sm text-red-800">{error}</p>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="border-t border-purple-300 p-4 bg-zinc-50">
          <div className="flex gap-3">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask about market structure, setups, or trading concepts..."
              disabled={isStreaming}
              rows={1}
              className="flex-1 resize-none rounded-xl border border-purple-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent disabled:bg-zinc-100 disabled:text-zinc-400 transition-all"
              style={{ minHeight: '48px', maxHeight: '120px' }}
              onInput={(e) => {
                e.target.style.height = 'auto';
                e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
              }}
            />
            <button
              onClick={handleSendMessage}
              disabled={!input.trim() || isStreaming}
              className="px-6 bg-purple-600 hover:bg-purple-700 disabled:bg-purple-300 text-white rounded-xl transition-all active:scale-95 flex items-center justify-center gap-2 font-semibold text-sm disabled:cursor-not-allowed"
            >
              {isStreaming ? (
                <Loader2 size={18} className="animate-spin" />
              ) : (
                <Send size={18} />
              )}
            </button>
          </div>
          <p className="text-[10px] text-zinc-500 mt-2 text-center font-mono uppercase tracking-widest">
            Press Enter to send • Shift+Enter for new line
          </p>
        </div>
      </div>
    </div>
  );
};

export default Chat;
