import React, { useState, useEffect } from 'react';
import type { DeadLetterJob } from '../types';
import { dlqApi } from '../services/api';
import { AlertTriangle, RefreshCw, Bot } from 'lucide-react';

interface DLQViewProps {
  onRefresh: () => void;
}

export const DLQView: React.FC<DLQViewProps> = ({ onRefresh }) => {
  const [dlqJobs, setDlqJobs] = useState<DeadLetterJob[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedDlq, setSelectedDlq] = useState<DeadLetterJob | null>(null);
  const [generatingAi, setGeneratingAi] = useState(false);

  const fetchDLQ = async () => {
    setLoading(true);
    try {
      const data = await dlqApi.list();
      setDlqJobs(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDLQ();
  }, []);

  const handleRetryDlq = async (dlqId: number) => {
    try {
      await dlqApi.retry(dlqId);
      alert('Job successfully re-queued from Dead Letter Queue!');
      setSelectedDlq(null);
      fetchDLQ();
      onRefresh();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to retry DLQ job.');
    }
  };

  const handleGenerateAiSummary = async (dlqId: number) => {
    setGeneratingAi(true);
    try {
      const updated = await dlqApi.generateSummary(dlqId);
      setSelectedDlq(updated);
      fetchDLQ();
    } catch (err: any) {
      alert('Failed to generate AI summary.');
    } finally {
      setGeneratingAi(false);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#f87171', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <AlertTriangle size={20} /> Dead Letter Queue (DLQ)
          </h2>
          <p style={{ fontSize: '0.825rem', color: 'var(--text-secondary)' }}>Permanently failed background jobs that exhausted all retry attempts</p>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={fetchDLQ}>
          <RefreshCw size={14} /> Refresh DLQ
        </button>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>DLQ Entry ID</th>
              <th>Job ID</th>
              <th>Task Handler</th>
              <th>Final Error Message</th>
              <th>Attempts</th>
              <th>Failed Worker</th>
              <th>Failed At</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={9} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>Loading DLQ entries...</td>
              </tr>
            ) : dlqJobs.length === 0 ? (
              <tr>
                <td colSpan={9} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>Dead Letter Queue is empty! No permanently failed jobs.</td>
              </tr>
            ) : (
              dlqJobs.map((item) => (
                <tr key={item.id}>
                  <td><strong>DLQ #{item.id}</strong></td>
                  <td>Job #{item.job_id}</td>
                  <td><code>{item.task_type}</code></td>
                  <td style={{ color: '#f87171', maxWidth: '240px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {item.final_error}
                  </td>
                  <td>{item.total_attempts} attempts</td>
                  <td><span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{item.worker_id || '—'}</span></td>
                  <td>{new Date(item.failed_at).toLocaleTimeString()}</td>
                  <td>
                    <span className="badge badge-DEAD_LETTER">{item.resolution_status}</span>
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '0.4rem' }}>
                      <button className="btn btn-primary btn-sm" onClick={() => setSelectedDlq(item)}>
                        <Bot size={12} /> Inspect / AI Diagnostic
                      </button>
                      <button className="btn btn-warning btn-sm" onClick={() => handleRetryDlq(item.id)}>
                        Retry
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {selectedDlq && (
        <div className="modal-overlay">
          <div className="modal-body" style={{ maxWidth: '640px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <div>
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#f87171', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <Bot size={20} /> Failure Analysis — DLQ #{selectedDlq.id}
                </h3>
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Job #{selectedDlq.job_id} ({selectedDlq.task_type})</span>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setSelectedDlq(null)}>Close</button>
            </div>

            <div style={{ backgroundColor: '#0f172a', padding: '1rem', borderRadius: '0.5rem', marginBottom: '1rem', fontSize: '0.85rem' }}>
              <div style={{ color: '#f87171', fontWeight: 600, marginBottom: '0.35rem' }}>Final Traceback Error:</div>
              <code style={{ fontSize: '0.8rem', color: '#fca5a5' }}>{selectedDlq.final_error}</code>
            </div>

            <div style={{ marginBottom: '1.25rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <h4 style={{ fontSize: '0.9rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <Bot size={16} color="#3b82f6" /> AI-Generated Failure Summary & Remediation
                </h4>
                <button className="btn btn-secondary btn-sm" onClick={() => handleGenerateAiSummary(selectedDlq.id)} disabled={generatingAi}>
                  {generatingAi ? 'Analyzing...' : 'Re-Run Diagnostic'}
                </button>
              </div>

              <div style={{ backgroundColor: '#0d1322', border: '1px solid #23304d', padding: '1rem', borderRadius: '0.5rem', fontSize: '0.85rem', color: '#cbd5e1', whiteSpace: 'pre-line' }}>
                {selectedDlq.ai_summary || 'No AI summary generated yet. Click "Re-Run Diagnostic" above to trigger failure analysis.'}
              </div>
            </div>

            <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end' }}>
              <button className="btn btn-secondary" onClick={() => setSelectedDlq(null)}>Close</button>
              <button className="btn btn-warning" onClick={() => handleRetryDlq(selectedDlq.id)}>
                Re-Queue Job Now
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
