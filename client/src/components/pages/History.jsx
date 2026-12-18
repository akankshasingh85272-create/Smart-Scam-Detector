import { useState, useEffect } from 'react';

function History() {
  const [scans, setScans] = useState([]);

  useEffect(() => {
    const savedHistory = JSON.parse(localStorage.getItem("scanHistory")) || [];
    setScans(savedHistory);
  }, []);

  return (
    <div className="history-page">
      <h2>Scan History</h2>
      {scans.length === 0 ? (
        <p>No scans yet.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Message</th>
              <th>Reason / Type</th>
              <th>Result</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {scans.map((scan, index) => (
              <tr key={index}>
                <td>{scan.text}</td>
                <td>{scan.scanType || scan.reason || 'N/A'}</td>
                <td>{scan.verdict}</td>
                <td>{scan.createdAt}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default History;