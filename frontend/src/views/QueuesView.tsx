import React, { useState } from 'react';
import type { Queue, QueuePriority, RetryStrategy } from '../types';
import { queuesApi } from '../services/api';
import { Pause, Play, Plus, Edit2 } from 'lucide-react';

interface QueuesViewProps {
  queues: Queue[];
  projectId: number;
  onRefresh: () => void;
  userRole: string;
}

export const QueuesView: React.FC<QueuesViewProps> = ({ queues, projectId, onRefresh }) => {
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState<Queue | null>(null);

  const [name, setName] = useState('');
  const [priority, setPriority] = useState<QueuePriority>('MEDIUM');
  const [concurrencyLimit, setConcurrencyLimit] = useState(5);
  const [retryStrategy, setRetryStrategy] = useState<RetryStrategy>('EXPONENTIAL');
  const [maxRetries, setMaxRetries] = useState(3);

  const [editConcurrency, setEditConcurrency] = useState(5);
  const [editPriority, setEditPriority] = useState<QueuePriority>('MEDIUM');

  const handleCreateQueue = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await queuesApi.create({
        project_id: projectId || 1,
        name,
        priority,
        concurrency_limit: concurrencyLimit,
        retry_strategy: retryStrategy,
        max_retries: maxRetries,
        base_backoff_seconds: 5
      });
      setShowCreateModal(false);
      setName('');
      onRefresh();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to create queue.');
    }
  };

  const handleTogglePause = async (q: Queue) => {
    try {
      if (q.is_paused) {
        await queuesApi.resume(q.id);
      } else {
        await queuesApi.pause(q.id);
      }
      onRefresh();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Operation forbidden or failed.');
    }
  };

  const handleUpdateQueue = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!showEditModal) return;
    try {
      await queuesApi.update(showEditModal.id, {
        concurrency_limit: editConcurrency,
        priority: editPriority
      });
      setShowEditModal(null);
      onRefresh();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to update queue.');
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Queue Management</h2>
          <p style={{ fontSize: '0.825rem', color: 'var(--text-secondary)' }}>Configure priorities, concurrency limits, and retry policies per queue</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
          <Plus size={16} /> Create Queue
        </button>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Queue Name</th>
              <th>Priority</th>
              <th>Concurrency Limit</th>
              <th>Retry Policy</th>
              <th>Status</th>
              <th>Stats (Active/Queued/Done)</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {queues.length === 0 ? (
              <tr>
                <td colSpan={7} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No queues found. Click "Create Queue" above to create one.</td>
              </tr>
            ) : (
              queues.map((q) => (
                <tr key={q.id}>
                  <td><strong>{q.name}</strong></td>
                  <td><span className={`priority-${q.priority}`}>[{q.priority}]</span></td>
                  <td>
                    <span style={{ fontWeight: 700, color: '#60a5fa' }}>{q.concurrency_limit}</span> max concurrent
                  </td>
                  <td>
                    <code>{q.retry_strategy}</code> ({q.max_retries} max retries)
                  </td>
                  <td>
                    {q.is_paused ? (
                      <span className="badge badge-STALE">PAUSED</span>
                    ) : (
                      <span className="badge badge-ACTIVE">ACTIVE</span>
                    )}
                  </td>
                  <td>
                    <span style={{ color: '#fbbf24', fontWeight: 600 }}>{q.active_jobs_count || 0}</span> active / {' '}
                    <span style={{ color: '#60a5fa' }}>{q.queued_jobs_count || 0}</span> queued / {' '}
                    <span style={{ color: '#34d399' }}>{q.completed_jobs_count || 0}</span> done
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '0.4rem' }}>
                      <button
                        className={`btn ${q.is_paused ? 'btn-success' : 'btn-warning'} btn-sm`}
                        onClick={() => handleTogglePause(q)}
                        title={q.is_paused ? 'Resume queue processing' : 'Pause queue processing'}
                      >
                        {q.is_paused ? <Play size={12} /> : <Pause size={12} />}
                        {q.is_paused ? 'Resume' : 'Pause'}
                      </button>

                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => {
                          setShowEditModal(q);
                          setEditConcurrency(q.concurrency_limit);
                          setEditPriority(q.priority);
                        }}
                      >
                        <Edit2 size={12} /> Edit
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {showCreateModal && (
        <div className="modal-overlay">
          <div className="modal-body">
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1rem' }}>Create New Job Queue</h3>
            <form onSubmit={handleCreateQueue}>
              <div className="form-group">
                <label>Queue Identifier Name</label>
                <input type="text" className="input-field" placeholder="e.g. email-processing" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>

              <div className="form-group">
                <label>Priority</label>
                <select className="input-field" value={priority} onChange={(e) => setPriority(e.target.value as QueuePriority)}>
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>

              <div className="form-group">
                <label>Concurrency Limit (Max simultaneous workers executing this queue)</label>
                <input type="number" min={1} max={50} className="input-field" value={concurrencyLimit} onChange={(e) => setConcurrencyLimit(Number(e.target.value))} required />
              </div>

              <div className="form-group">
                <label>Retry Strategy</label>
                <select className="input-field" value={retryStrategy} onChange={(e) => setRetryStrategy(e.target.value as RetryStrategy)}>
                  <option value="EXPONENTIAL">EXPONENTIAL BACKOFF</option>
                  <option value="LINEAR">LINEAR BACKOFF</option>
                  <option value="FIXED">FIXED DELAY</option>
                </select>
              </div>

              <div className="form-group">
                <label>Max Retries (Before DLQ)</label>
                <input type="number" min={0} max={10} className="input-field" value={maxRetries} onChange={(e) => setMaxRetries(Number(e.target.value))} required />
              </div>

              <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end', marginTop: '1.25rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowCreateModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Create Queue</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showEditModal && (
        <div className="modal-overlay">
          <div className="modal-body">
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1rem' }}>Edit Queue: {showEditModal.name}</h3>
            <form onSubmit={handleUpdateQueue}>
              <div className="form-group">
                <label>Concurrency Limit</label>
                <input type="number" min={1} max={50} className="input-field" value={editConcurrency} onChange={(e) => setEditConcurrency(Number(e.target.value))} required />
              </div>

              <div className="form-group">
                <label>Priority</label>
                <select className="input-field" value={editPriority} onChange={(e) => setEditPriority(e.target.value as QueuePriority)}>
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>

              <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end', marginTop: '1.25rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowEditModal(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
