import React, { useState, useEffect, useRef } from 'react';
import { Send, Sparkles, MessageCircle, HelpCircle, Loader2 } from 'lucide-react';
import { API_BASE_URL } from '../config';

interface ChatMessage {
  id?: string;
  sender: 'user' | 'ai';
  message_text: string;
  created_at?: string;
}

interface ChatbotProps {
  courseId: string;
  userId: string;
}

const QUICK_PROMPTS = [
  'Summarize the course syllabus',
  'Suggest the next lesson I should study',
  'Test me with a quick question',
  'Explain the core concept of this material'
];

export const Chatbot: React.FC<ChatbotProps> = ({ courseId, userId }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Fetch past conversation history
  const loadChatHistory = async () => {
    setLoadingHistory(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/courses/${courseId}/chat-history/${userId}`);
      if (response.ok) {
        const data = await response.json();
        setMessages(data);
      }
    } catch (err) {
      console.error('Failed to fetch chat logs:', err);
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    loadChatHistory();
  }, [courseId, userId]);

  // Auto scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSendMessage = async (text: string) => {
    if (!text.trim() || loading) return;

    // 1. Add user message locally
    const userMsg: ChatMessage = { sender: 'user', message_text: text };
    setMessages(prev => [...prev, userMsg]);
    setInputValue('');
    setLoading(true);

    try {
      // 2. Query chatbot endpoint
      const response = await fetch(`${API_BASE_URL}/api/courses/${courseId}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          message_text: text
        })
      });

      if (!response.ok) {
        throw new Error('Failed to get companion response.');
      }

      const data = await response.json();
      
      // 3. Add AI message locally
      setMessages(prev => [...prev, { sender: 'ai', message_text: data.reply }]);
    } catch (err: any) {
      console.error(err);
      setMessages(prev => [...prev, { 
        sender: 'ai', 
        message_text: 'Sorry, I encountered an issue generating a response. Please check your network connection.' 
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    handleSendMessage(inputValue);
  };

  // Basic formatter to render bold, bullet points and linebreaks in markdown
  const renderMessageText = (text: string) => {
    return text.split('\n').map((line, idx) => {
      // Bold text formatting **text** -> <strong>text</strong>
      const boldRegex = /\*\*(.*?)\*\*/g;
      
      const elements: React.ReactNode[] = [];
      let lastIndex = 0;
      let match;
      
      while ((match = boldRegex.exec(line)) !== null) {
        const textBefore = line.substring(lastIndex, match.index);
        const boldText = match[1];
        
        if (textBefore) elements.push(textBefore);
        elements.push(<strong key={match.index}>{boldText}</strong>);
        lastIndex = boldRegex.lastIndex;
      }
      
      const remainingText = line.substring(lastIndex);
      if (remainingText) elements.push(remainingText);

      const content = elements.length > 0 ? elements : line;

      // Unordered lists
      if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
        return (
          <li key={idx} style={{ marginLeft: '1rem', marginBottom: '0.25rem', listStyleType: 'disc' }}>
            {elements.length > 0 ? content : line.trim().substring(2)}
          </li>
        );
      }

      // Ordered lists (numbers)
      const numMatch = line.trim().match(/^(\d+)\.\s(.*)/);
      if (numMatch) {
        return (
          <li key={idx} style={{ marginLeft: '1rem', marginBottom: '0.25rem', listStyleType: 'decimal' }}>
            {numMatch[2]}
          </li>
        );
      }

      return (
        <p key={idx} style={{ marginBottom: line.trim() ? '0.5rem' : '1rem', minHeight: '1px' }}>
          {content}
        </p>
      );
    });
  };

  return (
    <div className="glass-card" style={{ 
      display: 'flex', 
      flexDirection: 'column', 
      height: '520px', 
      padding: '1.5rem',
      borderRadius: 'var(--radius-lg)' 
    }}>
      {/* Companion Header */}
      <div style={{ 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'space-between', 
        borderBottom: '1px solid var(--border-color)', 
        paddingBottom: '0.75rem',
        marginBottom: '1rem' 
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{ 
            backgroundColor: 'rgba(59, 130, 246, 0.1)', 
            padding: '0.5rem', 
            borderRadius: 'var(--radius-sm)',
            color: 'var(--primary)'
          }}>
            <Sparkles size={18} />
          </div>
          <div>
            <h4 style={{ fontSize: '1rem', fontWeight: 700 }}>AI Companion</h4>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Answers contextually from course text</p>
          </div>
        </div>
        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600 }}>
          Online
        </div>
      </div>

      {/* Messages Pane */}
      <div style={{ 
        flex: 1, 
        overflowY: 'auto', 
        paddingRight: '0.25rem',
        marginBottom: '1rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.75rem'
      }}>
        {loadingHistory ? (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
            <Loader2 className="spinner" size={24} />
          </div>
        ) : messages.length === 0 ? (
          <div style={{ 
            display: 'flex', 
            flexDirection: 'column', 
            alignItems: 'center', 
            justifyContent: 'center', 
            height: '100%',
            color: 'var(--text-secondary)',
            textAlign: 'center',
            padding: '2rem'
          }}>
            <MessageCircle size={32} style={{ marginBottom: '0.75rem', color: 'var(--text-muted)' }} />
            <p style={{ fontSize: '0.9rem', fontWeight: 600 }}>No chat messages yet</p>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
              Ask a question about the course, request summaries, or click a quick prompt chip below.
            </p>
          </div>
        ) : (
          messages.map((msg, idx) => {
            const isUser = msg.sender === 'user';
            return (
              <div 
                key={idx} 
                style={{
                  alignSelf: isUser ? 'flex-end' : 'flex-start',
                  maxWidth: '85%',
                  backgroundColor: isUser ? 'var(--primary)' : 'rgba(255, 255, 255, 0.05)',
                  border: isUser ? 'none' : '1px solid var(--border-color)',
                  borderRadius: isUser ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                  padding: '0.75rem 1.1rem',
                  fontSize: '0.9rem',
                  lineHeight: 1.5,
                  boxShadow: 'var(--shadow-sm)'
                }}
              >
                {renderMessageText(msg.message_text)}
              </div>
            );
          })
        )}
        {loading && (
          <div style={{
            alignSelf: 'flex-start',
            backgroundColor: 'rgba(255, 255, 255, 0.03)',
            border: '1px solid var(--border-color)',
            borderRadius: '16px 16px 16px 4px',
            padding: '0.75rem 1.1rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            fontSize: '0.85rem',
            color: 'var(--text-secondary)'
          }}>
            <Loader2 className="spinner" size={14} />
            <span>Thinking...</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick Prompts Chips */}
      {messages.length < 8 && !loading && (
        <div style={{ 
          display: 'flex', 
          gap: '0.5rem', 
          overflowX: 'auto', 
          paddingBottom: '0.5rem',
          marginBottom: '0.5rem',
          scrollbarWidth: 'none'
        }}>
          {QUICK_PROMPTS.map((prompt, idx) => (
            <button
              key={idx}
              onClick={() => handleSendMessage(prompt)}
              style={{
                flexShrink: 0,
                backgroundColor: 'rgba(255,255,255,0.02)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-secondary)',
                fontSize: '0.75rem',
                padding: '0.35rem 0.75rem',
                borderRadius: '20px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                display: 'flex',
                alignItems: 'center',
                gap: '0.25rem'
              }}
              onMouseEnter={e => {
                e.currentTarget.style.borderColor = 'var(--primary)';
                e.currentTarget.style.color = 'var(--text-primary)';
              }}
              onMouseLeave={e => {
                e.currentTarget.style.borderColor = 'var(--border-color)';
                e.currentTarget.style.color = 'var(--text-secondary)';
              }}
            >
              <HelpCircle size={10} /> {prompt}
            </button>
          ))}
        </div>
      )}

      {/* Form Input */}
      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '0.5rem' }}>
        <input
          type="text"
          value={inputValue}
          onChange={e => setInputValue(e.target.value)}
          placeholder="Ask a question about the lessons..."
          disabled={loading}
          style={{
            flex: 1,
            backgroundColor: 'rgba(0,0,0,0.2)',
            border: '1px solid var(--border-color)',
            borderRadius: 'var(--radius-md)',
            padding: '0.75rem 1rem',
            color: 'var(--text-primary)',
            fontSize: '0.9rem'
          }}
        />
        <button 
          type="submit" 
          className="btn btn-primary" 
          disabled={loading || !inputValue.trim()}
          style={{ padding: '0.75rem' }}
        >
          <Send size={18} />
        </button>
      </form>
    </div>
  );
};
