import React, { useState, useEffect } from 'react';
import { Search, Brain, Globe, FileText, CheckCircle2, Sparkles, AlertCircle } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import './index.css';

function App() {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [phase, setPhase] = useState(0);

  // Fake progressive loading phases to keep user engaged during the 20-30s wait
  useEffect(() => {
    let timers = [];
    if (loading) {
      setPhase(1); // Extracting Post
      timers.push(setTimeout(() => setPhase(2), 3000)); // Agent 1 Planning
      timers.push(setTimeout(() => setPhase(3), 8000)); // Web Search
      timers.push(setTimeout(() => setPhase(4), 18000)); // Agent 2 Synthesizing
    } else {
      setPhase(0);
    }
    return () => timers.forEach(clearTimeout);
  }, [loading]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!url) return;

    setLoading(true);
    setResult(null);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/explain', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ url }),
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || 'Failed to analyze post');
      }

      const data = await response.json();
      setResult(data.explanation);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <header className="hero">
        <h1 className="title" style={{fontSize: '2.5rem'}}>Contextual Mastodon Post Explainer</h1>
        <p className="subtitle">
          Paste any Mastodon post link below. The multi-agent AI will instantly research the topic across the web and explain the missing context for you.
        </p>
      </header>

      <main>
        <div className="glass-panel">
          <form className="search-form" onSubmit={handleSubmit}>
            <input
              type="url"
              className="search-input"
              placeholder="https://mastodon.social/@user/1234567890..."
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              disabled={loading}
              required
            />
            <button type="submit" className="search-button" disabled={loading || !url}>
              {loading ? <Sparkles className="animate-pulse" size={20} /> : <Search size={20} />}
              {loading ? 'Analyzing...' : 'Explain'}
            </button>
          </form>

          {!loading && !result && !error && (
            <div className="suggested-links">
              <span>Try these examples:</span>
              <div className="tags">
                <button type="button" className="tag-btn" onClick={() => setUrl("https://mastodon.social/@obrhoff/116702965419653903")}>
                  Pop Culture Meme
                </button>
                <button type="button" className="tag-btn" onClick={() => setUrl("https://mastodon.social/@arstechnica/116698984063039344")}>
                  Finance & Aerospace
                </button>
                <button type="button" className="tag-btn" onClick={() => setUrl("https://mastodon.social/@fribbledom/116703466669299589")}>
                  Programming Humor
                </button>
                <button type="button" className="tag-btn" onClick={() => setUrl("https://circumstances.run/@mawhrin/116703632427028480")}>
                  Data Science Quote
                </button>
              </div>
            </div>
          )}

          {error && (
            <div className="result-container glass-panel" style={{ marginTop: '2rem', borderColor: 'rgba(239, 68, 68, 0.3)' }}>
              <div className="result-header" style={{ color: '#ef4444' }}>
                <AlertCircle size={24} />
                <h3>Error Analysis</h3>
              </div>
              <p>{error}</p>
            </div>
          )}

          {loading && (
            <div className="loading-container">
              <div className="spinner"></div>
              <div className="loading-steps">
                <div className={`step ${phase > 1 ? 'done' : phase === 1 ? 'active' : ''}`}>
                  {phase > 1 ? <CheckCircle2 className="step-icon" /> : <FileText className="step-icon" />}
                  <span>1. Extracting post & multimodal context</span>
                </div>
                <div className={`step ${phase > 2 ? 'done' : phase === 2 ? 'active' : ''}`}>
                  {phase > 2 ? <CheckCircle2 className="step-icon" /> : <Brain className="step-icon" />}
                  <span>2. Agent 1: Generating research plan</span>
                </div>
                <div className={`step ${phase > 3 ? 'done' : phase === 3 ? 'active' : ''}`}>
                  {phase > 3 ? <CheckCircle2 className="step-icon" /> : <Globe className="step-icon" />}
                  <span>3. Web Search, Semantic Reranking & Deep Scraping</span>
                </div>
                <div className={`step ${phase > 4 ? 'done' : phase === 4 ? 'active' : ''}`}>
                  {phase > 4 ? <CheckCircle2 className="step-icon" /> : <Brain className="step-icon" />}
                  <span>4. Agent 2: Explaining final context</span>
                </div>
              </div>
            </div>
          )}

          {result && !loading && (
            <div className="result-container glass-panel" style={{ marginTop: '2rem' }}>
              <div className="result-header">
                <Sparkles size={24} color="var(--accent)" />
                <h3>Explained Context</h3>
              </div>
              <div className="markdown-body">
                <ReactMarkdown>{result}</ReactMarkdown>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
