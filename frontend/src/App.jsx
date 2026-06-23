import React, { useState, useRef, useEffect } from 'react';
import { fetchEventSource } from '@microsoft/fetch-event-source';
import ReactMarkdown from 'react-markdown';
import { Bot, User, Send, Plus, Loader2, Sparkles, LayoutDashboard } from 'lucide-react';
import './index.css';

function App() {
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: 'Hello! I am the NetSol AI Agent Platform Engine. How can I assist you today?',
      status: ''
    }
  ]);
  const [input, setInput] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleInput = (e) => {
    setInput(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleSubmit = async () => {
    if (!input.trim() || isGenerating) return;

    const userMessage = input.trim();
    setInput('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';

    const newMessageId = Date.now().toString();
    const assistantMessageId = (Date.now() + 1).toString();

    setMessages((prev) => [
      ...prev,
      { id: newMessageId, role: 'user', content: userMessage },
      { id: assistantMessageId, role: 'assistant', content: '', status: 'Connecting to NetSol Engine...' }
    ]);

    setIsGenerating(true);

    try {
      await fetchEventSource('http://localhost:8000/api/chat/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream',
        },
        body: JSON.stringify({
          message: userMessage,
          thread_id: 'react-frontend-session',
        }),
        onmessage(ev) {
          const { event, data } = ev;
          
          setMessages((prev) => 
            prev.map((msg) => {
              if (msg.id === assistantMessageId) {
                if (event === 'status') {
                  return { ...msg, status: data };
                } else if (event === 'token') {
                  return { ...msg, content: msg.content + data, status: '' };
                } else if (event === 'error') {
                   return { ...msg, content: msg.content + `\n\n**Error:** ${data}`, status: ''};
                }
              }
              return msg;
            })
          );
        },
        onerror(err) {
          console.error("EventSource failed:", err);
          setMessages((prev) => 
            prev.map((msg) => {
              if (msg.id === assistantMessageId) {
                return { ...msg, status: '', content: msg.content + '\n\n**Connection Error.** Please ensure the backend is running.' };
              }
              return msg;
            })
          );
          throw err; // Stop retrying
        }
      });
    } catch (error) {
      console.error('Chat error:', error);
    } finally {
      setIsGenerating(false);
      setMessages((prev) => 
        prev.map((msg) => {
          if (msg.id === assistantMessageId) {
            return { ...msg, status: '' };
          }
          return msg;
        })
      );
    }
  };

  return (
    <>
      <div className="bg-gradients"></div>
      
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Sparkles size={20} />
          </div>
          <span className="brand-text">NetSol Engine</span>
        </div>
        
        <button className="new-chat-btn" onClick={() => setMessages([{id: 'welcome', role: 'assistant', content: 'Hello! I am the NetSol AI Agent Platform Engine. How can I assist you today?', status: ''}])}>
          <Plus size={16} />
          New Chat
        </button>

        <div style={{marginTop: 'auto', display: 'flex', alignItems: 'center', gap: '12px', color: 'var(--text-secondary)', fontSize: '13px'}}>
          <LayoutDashboard size={16} />
          <span>v2.0 Architecture</span>
        </div>
      </aside>

      <main className="main-chat">
        <header className="chat-header">
          <h2>Agent Platform Session</h2>
        </header>

        <div className="messages-container">
          {messages.map((msg) => (
            <div key={msg.id} className={`message-wrapper ${msg.role}`}>
              <div className="message">
                <div className={`avatar ${msg.role}`}>
                  {msg.role === 'assistant' ? <Bot size={20} /> : <User size={20} />}
                </div>
                <div className="message-content">
                  {msg.status && (
                    <div className="status-indicator">
                      <Loader2 size={14} />
                      {msg.status}
                    </div>
                  )}
                  {msg.content ? (
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  ) : (
                    msg.role === 'assistant' && !msg.status && <span className="blinking-cursor"></span>
                  )}
                  {msg.role === 'assistant' && isGenerating && msg.id === messages[messages.length - 1].id && msg.content && (
                    <span className="blinking-cursor"></span>
                  )}
                </div>
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div className="input-area">
          <div className="input-container">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={handleInput}
              onKeyDown={handleKeyDown}
              placeholder="Message NetSol AI..."
              rows={1}
            />
            <button 
              className="send-btn" 
              onClick={handleSubmit}
              disabled={!input.trim() || isGenerating}
            >
              {isGenerating ? <Loader2 size={18} style={{ animation: 'spin 2s linear infinite' }} /> : <Send size={18} />}
            </button>
          </div>
        </div>
      </main>
    </>
  );
}

export default App;
