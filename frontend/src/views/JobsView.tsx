import React, { useState, useEffect } from 'react';
import type { Job, Queue, JobExecution, JobLog, JobType } from '../types';
import { jobsApi } from '../services/api';
import { Plus, Search, Filter, RefreshCw } from 'lucide-react';

interface JobsViewProps {
  queues: Queue[];
  onRefresh: () => void;
}

export const JobsView: React.FC<JobsViewProps> = ({ queues, onRefresh }) => {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [taskFilter, setTaskFilter] = useState<string>('');
  const [search, setSearch] = useState<string>('');
  const [loading, setLoading] = useState(false);

  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [executions, setExecutions] = useState<JobExecution[]>([]);
  const [logs, setLogs] = useState<JobLog[]>([]);

  const [showDispatchModal, setShowDispatchModal] = useState(false);
  const [dispatchQueueId, setDispatchQueueId] = useState<number>(queues[0]?.id || 1);
  const [taskType, setTaskType] = useState<string>('SEND_EMAIL');
  const [jobType, setJobType] = useState<JobType>('IMMEDIATE');
  const [priority, setPriority] = useState<number>(50);
  const [payloadText, setPayloadText] = useState<string>('{\n  "to": "user@example.com",\n  "subject": "Platform Alert"\n}');
  const [delaySeconds, setDelaySeconds] = useState<number>(10);
  const [cronExpression, setCronExpression] = useState<string>('*/5 * * * *');
  const [batchCount, setBatchCount] = useState<number>(10);

  const fetchJobs = async () => {
    setLoading(true);
    try {
      const data = await jobsApi.list({
        page,
        page_size: 15,
        status: statusFilter || undefined,
        task_type: taskFilter || undefined,
        search: search || undefined
      });
      setJobs(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, [page, statusFilter, taskFilter]);

  const handleOpenDetails = async (j: Job) => {
    setSelectedJob(j);
    try {
      const execs = await jobsApi.getExecutions(j.id);
      const lgs = await jobsApi.getLogs(j.id);
      setExecutions(execs);
      setLogs(lgs);
    } catch (err) {
      console.error(err);
    }
  };

  const handleDispatch = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      let parsedPayload = {};
      try {
        parsedPayload = JSON.parse(payloadText);
      } catch (e) {
        alert('Invalid JSON payload structure.');
        return;
      }

      if (jobType === 'BATCH') {
        const batchItems = Array.from({ length: batchCount }, (_, i) => ({
          ...parsedPayload,
          item_index: i + 1,
          batch_id: `batch-item-${i + 1}`
        }));
        await jobsApi.createBatch({
          queue_id: dispatchQueueId || queues[0]?.id || 1,
          task_type: taskType,
          batch_items: batchItems,
          priority
        });
      } else {
        await jobsApi.create({
          queue_id: dispatchQueueId || queues[0]?.id || 1,
          task_type: taskType,
          payload: parsedPayload,
          priority,
          job_type: jobType,
          delay_seconds: jobType === 'DELAYED' ? delaySeconds : undefined,
          cron_expression: jobType === 'RECURRING' ? cronExpression : undefined
        });
      }

      setShowDispatchModal(false);
      fetchJobs();
      onRefresh();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to dispatch job.');
    }
  };

  const handleRetryJob = async (jobId: number) => {
    try {
      await jobsApi.retry(jobId);
      if (selectedJob && selectedJob.id === jobId) {
        const updated = await jobsApi.getDetails(jobId);
        setSelectedJob(updated);
      }
      fetchJobs();
      onRefresh();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to retry job');
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Jobs Explorer</h2>
          <p style={{ fontSize: '0.825rem', color: 'var(--text-secondary)' }}>Inspect job state transitions, execution timelines, and trigger new background tasks</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowDispatchModal(true)}>
          <Plus size={16} /> Dispatch New Job
        </button>
      </div>

      <div className="card" style={{ padding: '1rem', marginBottom: '1.25rem', display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flex: 1, minWidth: '200px' }}>
          <Search size={16} color="var(--text-muted)" />
          <input
            type="text"
            className="input-field"
            placeholder="Search task type..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && fetchJobs()}
          />
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Filter size={16} color="var(--text-muted)" />
          <select className="input-field" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="QUEUED">QUEUED</option>
            <option value="SCHEDULED">SCHEDULED</option>
            <option value="RUNNING">RUNNING</option>
            <option value="COMPLETED">COMPLETED</option>
            <option value="FAILED">FAILED</option>
            <option value="DEAD_LETTER">DEAD LETTER</option>
          </select>

          <select className="input-field" value={taskFilter} onChange={(e) => setTaskFilter(e.target.value)}>
            <option value="">All Task Handlers</option>
            <option value="SEND_EMAIL">SEND_EMAIL</option>
            <option value="GENERATE_REPORT">GENERATE_REPORT</option>
            <option value="PROCESS_DATA">PROCESS_DATA</option>
            <option value="SEND_NOTIFICATION">SEND_NOTIFICATION</option>
            <option value="SIMULATE_FAILURE">SIMULATE_FAILURE</option>
          </select>

          <button className="btn btn-secondary btn-sm" onClick={fetchJobs}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Job ID</th>
              <th>Task Handler</th>
              <th>Type</th>
              <th>Priority</th>
              <th>Status</th>
              <th>Attempts</th>
              <th>Claimed By Worker</th>
              <th>Created At</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={9} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>Loading jobs...</td>
              </tr>
            ) : jobs.length === 0 ? (
              <tr>
                <td colSpan={9} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No jobs found matching criteria.</td>
              </tr>
            ) : (
              jobs.map((j) => (
                <tr key={j.id}>
                  <td><strong>#{j.id}</strong></td>
                  <td><code>{j.task_type}</code></td>
                  <td><span className="badge" style={{ backgroundColor: '#1e293b', color: '#94a3b8' }}>{j.job_type}</span></td>
                  <td><span className={`priority-${j.priority}`}>P-{j.priority}</span></td>
                  <td><span className={`badge badge-${j.status}`}>{j.status}</span></td>
                  <td>{j.attempts} / {j.max_retries}</td>
                  <td><span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{j.claimed_by_worker_id || '—'}</span></td>
                  <td>{new Date(j.created_at).toLocaleTimeString()}</td>
                  <td>
                    <button className="btn btn-secondary btn-sm" onClick={() => handleOpenDetails(j)}>
                      View Timeline
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1rem' }}>
        <span style={{ fontSize: '0.825rem', color: 'var(--text-secondary)' }}>Total Jobs: {total}</span>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span style={{ padding: '0.25rem 0.75rem', fontSize: '0.85rem' }}>Page {page}</span>
          <button className="btn btn-secondary btn-sm" disabled={jobs.length < 15} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      </div>

      {showDispatchModal && (
        <div className="modal-overlay">
          <div className="modal-body" style={{ maxWidth: '580px' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1rem' }}>Dispatch Background Job</h3>
            <form onSubmit={handleDispatch}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label>Target Queue</label>
                  <select className="input-field" value={dispatchQueueId} onChange={(e) => setDispatchQueueId(Number(e.target.value))}>
                    {queues.map((q) => (
                      <option key={q.id} value={q.id}>{q.name} (Limit: {q.concurrency_limit})</option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label>Registered Task Handler</label>
                  <select className="input-field" value={taskType} onChange={(e) => setTaskType(e.target.value)}>
                    <option value="SEND_EMAIL">SEND_EMAIL (Email Dispatch)</option>
                    <option value="GENERATE_REPORT">GENERATE_REPORT (Report Export)</option>
                    <option value="PROCESS_DATA">PROCESS_DATA (Data Processing)</option>
                    <option value="SEND_NOTIFICATION">SEND_NOTIFICATION (Push Alert)</option>
                    <option value="SIMULATE_FAILURE">SIMULATE_FAILURE (Failure & DLQ Demo)</option>
                  </select>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label>Job Execution Type</label>
                  <select className="input-field" value={jobType} onChange={(e) => setJobType(e.target.value as JobType)}>
                    <option value="IMMEDIATE">IMMEDIATE (Run ASAP)</option>
                    <option value="DELAYED">DELAYED (Execute after delay)</option>
                    <option value="RECURRING">RECURRING (Cron Expression)</option>
                    <option value="BATCH">BATCH (Batch of Jobs)</option>
                  </select>
                </div>

                <div className="form-group">
                  <label>Job Priority (1-100)</label>
                  <input type="number" min={1} max={100} className="input-field" value={priority} onChange={(e) => setPriority(Number(e.target.value))} />
                </div>
              </div>

              {jobType === 'DELAYED' && (
                <div className="form-group">
                  <label>Delay in Seconds</label>
                  <input type="number" min={1} max={3600} className="input-field" value={delaySeconds} onChange={(e) => setDelaySeconds(Number(e.target.value))} />
                </div>
              )}

              {jobType === 'RECURRING' && (
                <div className="form-group">
                  <label>Cron Expression (e.g. */5 * * * *)</label>
                  <input type="text" className="input-field" value={cronExpression} onChange={(e) => setCronExpression(e.target.value)} placeholder="*/5 * * * *" />
                </div>
              )}

              {jobType === 'BATCH' && (
                <div className="form-group">
                  <label>Batch Size (Number of jobs)</label>
                  <input type="number" min={1} max={1000} className="input-field" value={batchCount} onChange={(e) => setBatchCount(Number(e.target.value))} />
                </div>
              )}

              <div className="form-group">
                <label>JSON Payload Structure</label>
                <textarea
                  className="input-field"
                  rows={4}
                  style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}
                  value={payloadText}
                  onChange={(e) => setPayloadText(e.target.value)}
                />
              </div>

              <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end', marginTop: '1.25rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowDispatchModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Dispatch Job</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {selectedJob && (
        <div className="modal-overlay">
          <div className="modal-body" style={{ maxWidth: '680px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <div>
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>Job Timeline #{selectedJob.id}</h3>
                <span className={`badge badge-${selectedJob.status}`}>{selectedJob.status}</span>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setSelectedJob(null)}>Close</button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.25rem', backgroundColor: '#0f172a', padding: '1rem', borderRadius: '0.5rem', fontSize: '0.85rem' }}>
              <div><strong>Task Type:</strong> <code>{selectedJob.task_type}</code></div>
              <div><strong>Attempts:</strong> {selectedJob.attempts} / {selectedJob.max_retries}</div>
              <div><strong>Claimed Worker:</strong> {selectedJob.claimed_by_worker_id || 'None'}</div>
              <div><strong>Created At:</strong> {new Date(selectedJob.created_at).toLocaleString()}</div>
            </div>

            <h4 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: '0.5rem' }}>Execution Attempt Log</h4>
            <div style={{ marginBottom: '1.25rem', maxHeight: '180px', overflowY: 'auto' }}>
              {executions.length === 0 ? (
                <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>No execution attempts recorded yet.</p>
              ) : (
                executions.map((ex) => (
                  <div key={ex.id} style={{ borderLeft: '3px solid #3b82f6', paddingLeft: '0.75rem', marginBottom: '0.5rem', fontSize: '0.8rem' }}>
                    <div style={{ fontWeight: 600 }}>Attempt #{ex.attempt_number} — <span className={`badge badge-${ex.status}`}>{ex.status}</span> on Worker {ex.worker_id}</div>
                    {ex.error_message && <div style={{ color: '#f87171', marginTop: '0.2rem' }}>Error: {ex.error_message}</div>}
                    <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>{new Date(ex.started_at).toLocaleTimeString()}</div>
                  </div>
                ))
              )}
            </div>

            <h4 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: '0.5rem' }}>System Logs</h4>
            <div style={{ backgroundColor: '#090d16', padding: '0.75rem', borderRadius: '0.5rem', fontFamily: 'monospace', fontSize: '0.75rem', color: '#94a3b8', maxHeight: '160px', overflowY: 'auto' }}>
              {logs.map((lg) => (
                <div key={lg.id}>[{new Date(lg.timestamp).toLocaleTimeString()}] [{lg.log_level}] {lg.message}</div>
              ))}
            </div>

            {(selectedJob.status === 'FAILED' || selectedJob.status === 'DEAD_LETTER') && (
              <div style={{ marginTop: '1.25rem', display: 'flex', justifyContent: 'flex-end' }}>
                <button className="btn btn-warning" onClick={() => handleRetryJob(selectedJob.id)}>
                  Manual Retry Job
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
