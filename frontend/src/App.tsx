import React, { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import type { ViewTab } from './components/Sidebar';
import { AuthModal } from './components/AuthModal';
import { OverviewView } from './views/OverviewView';
import { QueuesView } from './views/QueuesView';
import { JobsView } from './views/JobsView';
import { WorkersView } from './views/WorkersView';
import { DLQView } from './views/DLQView';
import { authApi, metricsApi, queuesApi, jobsApi, workersApi } from './services/api';
import type { User, Metrics, Queue, Job, Worker } from './types';

export const App: React.FC = () => {
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [user, setUser] = useState<User | null>(null);
  const [currentTab, setCurrentTab] = useState<ViewTab>('overview');

  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [queues, setQueues] = useState<Queue[]>([]);
  const [recentJobs, setRecentJobs] = useState<Job[]>([]);
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [dlqCount, setDlqCount] = useState(0);

  const fetchUserData = async () => {
    try {
      const u = await authApi.getMe();
      setUser(u);
    } catch (err) {
      setToken(null);
      localStorage.removeItem('token');
    }
  };

  const fetchDashboardData = async () => {
    try {
      const m = await metricsApi.get();
      setMetrics(m);
      setDlqCount(m.dead_letter_jobs || 0);

      const q = await queuesApi.list();
      setQueues(q);

      const j = await jobsApi.list({ page: 1, page_size: 10 });
      setRecentJobs(j.items || []);

      const w = await workersApi.list();
      setWorkers(w);
    } catch (err) {
      console.error('Error fetching dashboard data:', err);
    }
  };

  useEffect(() => {
    if (token) {
      fetchUserData();
      fetchDashboardData();

      const interval = setInterval(fetchDashboardData, 3000);
      return () => clearInterval(interval);
    }
  }, [token]);

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
  };

  if (!token || !user) {
    return <AuthModal onSuccess={(tok, u) => { setToken(tok); setUser(u); }} />;
  }

  return (
    <div className="app-container">
      <Sidebar
        currentTab={currentTab}
        onSelectTab={setCurrentTab}
        queuedCount={metrics?.queued_jobs}
        dlqCount={dlqCount}
      />

      <div className="main-wrapper">
        <Navbar
          user={user}
          onLogout={handleLogout}
          onRefresh={fetchDashboardData}
        />

        <main className="content-area">
          {currentTab === 'overview' && (
            <OverviewView
              metrics={metrics}
              queues={queues}
              recentJobs={recentJobs}
              onNavigateTab={setCurrentTab}
            />
          )}

          {currentTab === 'queues' && (
            <QueuesView
              queues={queues}
              projectId={1}
              onRefresh={fetchDashboardData}
              userRole={user.role}
            />
          )}

          {currentTab === 'jobs' && (
            <JobsView
              queues={queues}
              onRefresh={fetchDashboardData}
            />
          )}

          {currentTab === 'workers' && (
            <WorkersView
              workers={workers}
              onRefresh={fetchDashboardData}
            />
          )}

          {currentTab === 'dlq' && (
            <DLQView
              onRefresh={fetchDashboardData}
            />
          )}
        </main>
      </div>
    </div>
  );
};

export default App;
