// frontend/src/components/ChatWidget.tsx
import { useState, useEffect, useRef } from 'react';
import { createChatSession, sendChatMessageStream } from '../services/api';

export function ChatWidget() {
  const [messages, setMessages] = useState<Array<{ sender: string; content: string }>>([
    { sender: "assistant", content: "Hello! Welcome to MoinSystems AI. How can I assist you today?" }
  ]);
  const [input, setInput] = useState("");
  const [sessionToken, setSessionToken] = useState<string | null>(null);
  const [sessionInitialized, setSessionInitialized] = useState(false);
  const [leadState, setLeadState] = useState<string | null>(null);
  const [inlineError, setInlineError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [lastFailedMessage, setLastFailedMessage] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (sessionInitialized) return;
    setSessionInitialized(true);

    createChatSession()
      .then(data => {
        setSessionToken(data.session_token);
        console.log("Session initialized successfully:", data.session_token);
      })
      .catch(err => {
        console.error("Failed to initialize session:", err);
        setInlineError("Could not connect to chat session. Please refresh.");
      });
  }, [sessionInitialized]);

  // Auto-scroll chat history for accessibility & convenience
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (messageToSend?: string) => {
    const text = messageToSend || input.trim();
    if (!text || !sessionToken || loading) return;

    if (!messageToSend) {
      setInput("");
    }
    setLoading(true);
    setInlineError(null);
    setLastFailedMessage(null);

    if (!messageToSend) {
      setMessages(prev => [
        ...prev,
        { sender: "user", content: text },
        { sender: "assistant", content: "" }
      ]);
    } else {
      setMessages(prev => [
        ...prev,
        { sender: "assistant", content: "" }
      ]);
    }

    try {
      await sendChatMessageStream(
        sessionToken, 
        text, 
        (chunk) => {
          setMessages(prev => {
            const newMessages = [...prev];
            const lastMessage = newMessages[newMessages.length - 1];
            if (lastMessage) {
              lastMessage.content += chunk;
            }
            return [...newMessages];
          });
        },
        (metadata) => {
          if (metadata.lead_state) {
            setLeadState(metadata.lead_state);
          }
        }
      );
    } catch (err) {
      console.error("Streaming error:", err);
      setLastFailedMessage(text);
      setInlineError("Network error or server timeout. Click retry to try again.");
      setMessages(prev => [
        ...prev,
        { sender: "assistant", content: "⚠️ Error: Failed to receive response from server." }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const getPlaceholder = () => {
    if (leadState === 'engaged_visitor') {
      return "e.g., My email is name@example.com";
    }
    return "Type a message...";
  };

  return (
    <div 
      role="region" 
      aria-label="MoinSystems AI Customer Support Chat"
      style={{ maxWidth: '400px', margin: '20px auto', fontFamily: 'sans-serif', border: '1px solid #ccc', borderRadius: '8px', overflow: 'hidden', boxShadow: '0 4px 6px rgba(0,0,0,0.1)' }}
    >
      {/* Header */}
      <div style={{ background: '#2563eb', color: 'white', padding: '12px', fontWeight: 'bold', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span>MoinSystems AI Support</span>
        <span aria-label={sessionToken ? "Connection active" : "Connecting"} style={{ fontSize: '12px' }}>
          {sessionToken ? "🟢" : "🔴"}
        </span>
      </div>

      {/* Message History Log with ARIA live region */}
      <div 
        role="log" 
        aria-live="polite" 
        aria-relevant="additions"
        aria-atomic="false"
        style={{ height: '300px', overflowY: 'auto', padding: '12px', background: '#f9fafb' }}
      >
        {messages.map((m, i) => (
          <div key={i} style={{ marginBottom: '8px', textAlign: m.sender === 'user' ? 'right' : 'left' }}>
            <div 
              style={{ 
                display: 'inline-block', 
                padding: '8px 12px', 
                borderRadius: '6px', 
                background: m.sender === 'user' ? '#2563eb' : '#e5e7eb', 
                color: m.sender === 'user' ? 'white' : 'black', 
                whiteSpace: 'pre-wrap',
                maxWidth: '80%',
                textAlign: 'left'
              }}
            >
              <strong>{m.sender === 'user' ? 'You' : 'AI'}: </strong>
              {m.content}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Error & Retry Banner (Accessible Alert Region) */}
      {inlineError && (
        <div 
          role="alert" 
          style={{ background: '#fee2e2', color: '#991b1b', padding: '8px 12px', fontSize: '12px', borderTop: '1px solid #fecaca', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
        >
          <span>⚠️ {inlineError}</span>
          {lastFailedMessage && (
            <button 
              onClick={() => handleSend(lastFailedMessage)}
              aria-label="Retry sending failed message"
              style={{ background: '#dc2626', color: 'white', border: 'none', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', fontSize: '11px', fontWeight: 'bold' }}
              disabled={loading}
            >
              Retry
            </button>
          )}
        </div>
      )}

      {leadState === 'engaged_visitor' && !inlineError && (
        <div style={{ background: '#eff6ff', color: '#1e40af', padding: '6px 12px', fontSize: '11px', borderTop: '1px solid #dbeafe' }}>
          💡 Tip: Include context like "My email is..." for instant recognition.
        </div>
      )}

      {/* Input Form Footer */}
      <div style={{ display: 'flex', borderTop: '1px solid #ccc' }}>
        <label htmlFor="chat-input-field" className="sr-only" style={{ display: 'none' }}>Type your message</label>
        <input 
          id="chat-input-field"
          type="text"
          value={input} 
          onChange={e => setInput(e.target.value)} 
          onKeyDown={e => e.key === 'Enter' && handleSend()}
          placeholder={getPlaceholder()} 
          aria-label="Chat message input"
          style={{ flex: 1, padding: '10px', border: 'none', outline: 'none' }}
          disabled={loading}
        />
        <button 
          onClick={() => handleSend()} 
          aria-label="Send message"
          style={{ background: '#2563eb', color: 'white', border: 'none', padding: '0 16px', cursor: loading ? 'not-allowed' : 'pointer', opacity: loading ? 0.7 : 1 }}
          disabled={loading}
        >
          {loading ? "..." : "Send"}
        </button>
      </div>
    </div>
  );
}