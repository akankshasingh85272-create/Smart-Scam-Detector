import { useState } from 'react';
import axios from 'axios';

// Agar tumne deployment ke liye config.js banaya hai to yahan wahi API_URL import karke use karo
import { API_URL } from '../../config';
const API = API_URL;

const escapeRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function Highlighted({ text, words }) {
  if (!words || words.length === 0) return <span>{text}</span>;
  const pattern = new RegExp('\\b(' + words.map(escapeRegex).join('|') + ')\\b', 'gi');
  return text.split(pattern).map((part, i) =>
    i % 2 === 1 ? <mark key={i} className="hl">{part}</mark> : <span key={i}>{part}</span>
  );
}

function ScanPage() {
  const [scanType, setScanType] = useState('message');
  const [input, setInput] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleScan = async () => {
    if (input.trim() === '') return;
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const endpoint = scanType === 'message' ? `${API}/api/scan` : `${API}/api/scan/url`;
      const payload = scanType === 'message' ? { text: input } : { url: input };
      const res = await axios.post(endpoint, payload);
      setResult(res.data);
    const oldHistory = JSON.parse(localStorage.getItem("scanHistory")) || [];
    const newScan = {
    text: input,
    verdict: res.data.verdict || res.data.result,
    confidence: res.data.confidence,
    scanType: res.data.scanType || res.data.type,
    createdAt: new Date().toLocaleString()
  };
  localStorage.setItem("scanHistory", JSON.stringify([newScan, ...oldHistory]));
    
  } catch (err) {
      console.log(err);
      setError('Scan failed. Please check that the servers are running and try again.');
    } finally {
      setLoading(false);
    }
  };

  const switchType = (type) => {
    setScanType(type);
    setInput('');
    setResult(null);
    setError('');
  };

  return (
    <div className="scan-page">
      <h2>Check a Message or Link</h2>

      <div className="scan-toggle">
        <button className={scanType === 'message' ? 'active' : ''} onClick={() => switchType('message')}>
          Message
        </button>
        <button className={scanType === 'url' ? 'active' : ''} onClick={() => switchType('url')}>
          URL
        </button>
      </div>

      <textarea
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder={scanType === 'message' ? 'Paste the message here (links inside it are checked too)' : 'Paste the URL here'}
      />
      <button onClick={handleScan} disabled={loading}>
        {loading ? 'Scanning...' : 'Scan'}
      </button>

      {error && <p>{error}</p>}

      {result && (
        <div className="result-card">
          <h3>Result: {result.verdict}</h3>
          <p>Confidence: {result.confidence}%</p>
          {result.scamType && <p><b>Type:</b> {result.scamType}</p>}
          <p>Reason: {result.reason}</p>

          {result.verdict === 'Scam' && result.topWords?.length > 0 && (
            <p className="highlighted-text">
              <Highlighted text={result.text} words={result.topWords} />
            </p>
          )}

          {result.urls?.length > 0 && (
            <ul>
              {result.urls.map((u, i) => (
                <li key={i}>{u.url} — {u.verdict} ({u.confidence}%)</li>
              ))}
            </ul>
          )}

          {result.advice && <div className="advice">{result.advice}</div>}
        </div>
      )}
    </div>
  );
}

export default ScanPage;