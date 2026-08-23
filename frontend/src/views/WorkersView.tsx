import React from 'react';
import type { Worker } from '../types';
import { Cpu, AlertTriangle } from 'lucide-react';

interface WorkersViewProps {
  workers: Worker[];
  onRefresh: () => void;
}

export const WorkersView: React.FC<WorkersViewProps> = ({ workers }) => {
  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Distributed Worker Monitor</h2>
          <p style={{ fontSize: '0.825rem', color: 'var(--text-secondary)' }}>Monitor registered background worker nodes, heartbeat status, and active job allocation</p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem' }}>
        {workers.length === 0 ? (
          <div className="card" style={{ gridColumn: '1 / -1', textAlign: 'center', color: 'var(--text-muted)' }}>
            No worker instances registered. Run backend worker process (<code>python -m app.workers.worker</code>) or Docker Compose!
          </div>
        ) : (
          workers.map((w) => (
            <div key={w.id} className="card" style={{ marginBottom: 0 }}>
              <div className="card-header">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ padding: '0.4rem', borderRadius: '0.375rem', backgroundColor: w.status === 'ACTIVE' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(245, 158, 11, 0.15)', color: w.status === 'ACTIVE' ? '#10b981' : '#f59e0b' }}>
                    <Cpu size={20} />
                  </div>
                  <div>
                    <h3 style={{ fontSize: '0.95rem', fontWeight: 700 }}>{w.worker_name}</h3>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>PID: {w.pid} • {w.hostname}</div>
                  </div>
                </div>
                <span className={`badge badge-${w.status}`}>{w.status}</span>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem', marginTop: '0.5rem', fontSize: '0.85rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Currently Executing:</span>
                  <span style={{ fontWeight: 700, color: '#fbbf24' }}>{w.active_jobs_count} jobs</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Total Jobs Processed:</span>
                  <span style={{ fontWeight: 700, color: '#34d399' }}>{w.processed_jobs_count}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Last Heartbeat:</span>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-primary)' }}>{new Date(w.last_heartbeat).toLocaleTimeString()}</span>
                </div>
              </div>

              {w.status === 'STALE' && (
                <div style={{ marginTop: '0.85rem', padding: '0.5rem', backgroundColor: 'rgba(245, 158, 11, 0.15)', borderRadius: '0.375rem', color: '#fbbf24', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <AlertTriangle size={14} />
                  <span>Missed heartbeats! Stale recovery auto-requeues orphaned jobs.</span>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
