export type UserRole = 'ADMIN' | 'MEMBER' | 'VIEWER';
export type QueuePriority = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type RetryStrategy = 'FIXED' | 'LINEAR' | 'EXPONENTIAL';
export type JobStatus = 'QUEUED' | 'SCHEDULED' | 'CLAIMED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'DEAD_LETTER';
export type JobType = 'IMMEDIATE' | 'DELAYED' | 'SCHEDULED' | 'RECURRING' | 'BATCH';
export type WorkerStatus = 'ACTIVE' | 'IDLE' | 'STALE' | 'SHUTDOWN';
export type DLQResolutionStatus = 'UNRESOLVED' | 'RETRIED' | 'DISCARDED';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  created_at: string;
}

export interface Project {
  id: number;
  organization_id: number;
  name: string;
  description?: string;
  created_at: string;
  updated_at: string;
}

export interface Queue {
  id: number;
  project_id: number;
  name: string;
  priority: QueuePriority;
  concurrency_limit: number;
  retry_strategy: RetryStrategy;
  max_retries: number;
  base_backoff_seconds: number;
  is_paused: boolean;
  created_at: string;
  active_jobs_count?: number;
  queued_jobs_count?: number;
  completed_jobs_count?: number;
  failed_jobs_count?: number;
}

export interface Job {
  id: number;
  queue_id: number;
  project_id: number;
  task_type: string;
  payload: Record<string, any>;
  priority: number;
  status: JobStatus;
  job_type: JobType;
  execute_after?: string;
  cron_expression?: string;
  batch_id?: string;
  idempotency_key?: string;
  attempts: number;
  max_retries: number;
  last_error?: string;
  claimed_by_worker_id?: string;
  created_at: string;
  updated_at: string;
}

export interface JobExecution {
  id: number;
  job_id: number;
  worker_id: string;
  status: JobStatus;
  attempt_number: number;
  started_at: string;
  finished_at?: string;
  error_message?: string;
}

export interface JobLog {
  id: number;
  job_id: number;
  execution_id?: number;
  log_level: string;
  message: string;
  timestamp: string;
}

export interface Worker {
  id: string;
  worker_name: string;
  status: WorkerStatus;
  hostname: string;
  pid: number;
  active_jobs_count: number;
  processed_jobs_count: number;
  last_heartbeat: string;
  started_at: string;
}

export interface DeadLetterJob {
  id: number;
  job_id: number;
  queue_id: number;
  task_type: string;
  payload: Record<string, any>;
  final_error: string;
  total_attempts: number;
  failed_at: string;
  worker_id?: string;
  ai_summary?: string;
  resolution_status: DLQResolutionStatus;
}

export interface Metrics {
  total_jobs: number;
  queued_jobs: number;
  running_jobs: number;
  completed_jobs: number;
  failed_jobs: number;
  dead_letter_jobs: number;
  active_workers: number;
  stale_workers: number;
  total_queues: number;
  throughput_per_minute: number;
  success_rate_percentage: number;
}
