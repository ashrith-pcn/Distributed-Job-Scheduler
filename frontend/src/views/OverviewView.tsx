import React from 'react';
import type { Metrics, Queue, Job } from '../types';
import { Cpu, CheckCircle2, AlertTriangle, Clock, Activity, Server } from 'lucide-react';

interface OverviewViewProps {
  metrics: Metrics | null;
  queues: Queue[];
  recentJobs: Job[];
  onNavigateTab: (tab: any) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({ metrics, queues, recentJobs, onNavigateTab }) => {
  if (!metrics) {
    return <div style={{ color: 'var(--text-secondary)' }}>Loading system statistics...</div>;
  }

  return (
    <div>
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon" style={{ backgroundColor: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' }}>
            <Cpu size={24} />
          </div>
          <div>
            <div className="stat-val">{metrics.total_jobs}</div>
            <div className="stat-lbl">Total Jobs Submitted</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon" style={{ backgroundColor: 'rgba(245, 158, 11, 0.15)', color: '#f59e0b' }}>
            <Clock size={24} />
          </div>
          <div>
            <div className="stat-val">{metrics.queued_jobs + metrics.running_jobs}</div>
            <div className="stat-lbl">Queued & Active</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon" style={{ backgroundColor: 'rgba(16, 185, 129, 0.15)', color: '#10b981' }}>
            <CheckCircle2 size={24} />
          </div>
          <div>
            <div className="stat-val">{metrics.completed_jobs}</div>
            <div className="stat-lbl">Completed Successfully</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon" style={{ backgroundColor: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' }}>
            <AlertTriangle size={24} />
          </div>
          <div>
            <div className="stat-val">{metrics.dead_letter_jobs}</div>
            <div className="stat-lbl">Dead Letter Queue</div>
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem', marginBottom: '1.75rem' }}>
        <div className="card">
          <div className="card-header">
            <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Activity size={18} color="#3b82f6" />
              <span>Real-Time Performance</span>
            </div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>System Throughput</span>
              <span style={{ fontWeight: 700, color: '#60a5fa' }}>{metrics.throughput_per_minute} jobs/min</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Execution Success Rate</span>
              <span style={{ fontWeight: 700, color: '#34d399' }}>{metrics.success_rate_percentage}%</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Active Worker Nodes</span>
              <span style={{ fontWeight: 700, color: '#c084fc' }}>{metrics.active_workers} Active</span>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Server size={18} color="#10b981" />
              <span>Queue Depth & Health</span>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigateTab('queues')}>View Queues</button>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {queues.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>No active queues found.</p>
            ) : (
              queues.map((q) => (
                <div key={q.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.5rem 0.75rem', backgroundColor: '#0f172a', borderRadius: '0.5rem' }}>
                  <div>
                    <span style={{ fontWeight: 600, fontSize: '0.9rem' }}>{q.name}</span>
                    <span className={`priority-${q.priority}`} style={{ marginLeft: '0.5rem', fontSize: '0.75rem' }}>
                      [{q.priority}]
                    </span>
                  </div>
                  <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                    {q.is_paused && <span className="badge badge-STALE">PAUSED</span>}
                    <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                      Limit: <strong>{q.concurrency_limit}</strong>
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="card-title">Recent Job Executions</div>
          <button className="btn btn-secondary btn-sm" onClick={() => onNavigateTab('jobs')}>Jobs Explorer</button>
        </div>
        <table className="data-table">
          <thead>
            <tr>
              <th>Job ID</th>
              <th>Task Type</th>
              <th>Priority</th>
              <th>Status</th>
              <th>Attempts</th>
              <th>Created At</th>
            </tr>
          </thead>
          <tbody>
            {recentJobs.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No recent jobs. Click "Seed Demo Data" above to populate!</td>
              </tr>
            ) : (
              recentJobs.slice(0, 8).map((j) => (
                <tr key={j.id}>
                  <td><strong>#{j.id}</strong></td>
                  <td><code>{j.task_type}</code></td>
                  <td><span className={`priority-${j.priority}`}>P-{j.priority}</span></td>
                  <td><span className={`badge badge-${j.status}`}>{j.status}</span></td>
                  <td>{j.attempts} / {j.max_retries}</td>
                  <td>{new Date(j.created_at).toLocaleTimeString()}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
