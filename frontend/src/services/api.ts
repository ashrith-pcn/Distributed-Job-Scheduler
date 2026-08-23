import axios from 'axios';
import type { Metrics, Queue, Job, Worker, DeadLetterJob, JobExecution, JobLog, Project, User } from '../types';

const API_BASE = 'http://localhost:8000/api/v1';

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  login: async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password });
    return res.data;
  },
  register: async (email: string, password: string, full_name: string, role: string) => {
    const res = await api.post('/auth/register', { email, password, full_name, role });
    return res.data;
  },
  getMe: async (): Promise<User> => {
    const res = await api.get('/auth/me');
    return res.data;
  },
};

export const projectsApi = {
  list: async (): Promise<Project[]> => {
    const res = await api.get('/projects');
    return res.data;
  },
  create: async (name: string, description?: string): Promise<Project> => {
    const res = await api.post('/projects', { name, description });
    return res.data;
  },
};

export const queuesApi = {
  list: async (projectId?: number): Promise<Queue[]> => {
    const res = await api.get('/queues', { params: { project_id: projectId } });
    return res.data;
  },
  create: async (data: Partial<Queue>): Promise<Queue> => {
    const res = await api.post('/queues', data);
    return res.data;
  },
  update: async (queueId: number, data: Partial<Queue>): Promise<Queue> => {
    const res = await api.patch(`/queues/${queueId}`, data);
    return res.data;
  },
  pause: async (queueId: number): Promise<Queue> => {
    const res = await api.post(`/queues/${queueId}/pause`);
    return res.data;
  },
  resume: async (queueId: number): Promise<Queue> => {
    const res = await api.post(`/queues/${queueId}/resume`);
    return res.data;
  },
};

export const jobsApi = {
  list: async (params?: { page?: number; page_size?: number; queue_id?: number; status?: string; task_type?: string; search?: string }) => {
    const res = await api.get('/jobs', { params });
    return res.data;
  },
  getDetails: async (jobId: number): Promise<Job> => {
    const res = await api.get(`/jobs/${jobId}`);
    return res.data;
  },
  getExecutions: async (jobId: number): Promise<JobExecution[]> => {
    const res = await api.get(`/jobs/${jobId}/executions`);
    return res.data;
  },
  getLogs: async (jobId: number): Promise<JobLog[]> => {
    const res = await api.get(`/jobs/${jobId}/logs`);
    return res.data;
  },
  create: async (data: any): Promise<Job> => {
    const res = await api.post('/jobs', data);
    return res.data;
  },
  createBatch: async (data: { queue_id: number; task_type: string; batch_items: any[]; priority?: number }): Promise<Job[]> => {
    const res = await api.post('/jobs/batch', data);
    return res.data;
  },
  retry: async (jobId: number): Promise<Job> => {
    const res = await api.post(`/jobs/${jobId}/retry`);
    return res.data;
  },
};

export const workersApi = {
  list: async (): Promise<Worker[]> => {
    const res = await api.get('/workers');
    return res.data;
  },
};

export const dlqApi = {
  list: async (): Promise<DeadLetterJob[]> => {
    const res = await api.get('/dlq');
    return res.data;
  },
  retry: async (dlqId: number): Promise<Job> => {
    const res = await api.post(`/dlq/${dlqId}/retry`);
    return res.data;
  },
  generateSummary: async (dlqId: number): Promise<DeadLetterJob> => {
    const res = await api.post(`/dlq/${dlqId}/generate-summary`);
    return res.data;
  },
};

export const metricsApi = {
  get: async (): Promise<Metrics> => {
    const res = await api.get('/metrics');
    return res.data;
  },
  seedDemo: async () => {
    const res = await api.post('/seed-demo-data');
    return res.data;
  },
};
