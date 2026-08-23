import React from 'react';
import { LayoutDashboard, Layers, Cpu, AlertTriangle, CpuIcon } from 'lucide-react';

export type ViewTab = 'overview' | 'queues' | 'jobs' | 'workers' | 'dlq';

interface SidebarProps {
  currentTab: ViewTab;
  onSelectTab: (tab: ViewTab) => void;
  queuedCount?: number;
  dlqCount?: number;
}

export const Sidebar: React.FC<SidebarProps> = ({ currentTab, onSelectTab, queuedCount = 0, dlqCount = 0 }) => {
  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div style={{ padding: '0.4rem', borderRadius: '0.5rem', backgroundColor: 'var(--primary)', color: '#fff', display: 'flex', alignItems: 'center' }}>
          <CpuIcon size={20} />
        </div>
        <span>Codity JobScheduler</span>
      </div>

      <ul className="sidebar-menu">
        <li>
          <a
            className={`nav-item ${currentTab === 'overview' ? 'active' : ''}`}
            onClick={() => onSelectTab('overview')}
          >
            <LayoutDashboard size={18} />
            <span>Overview</span>
          </a>
        </li>
        <li>
          <a
            className={`nav-item ${currentTab === 'queues' ? 'active' : ''}`}
            onClick={() => onSelectTab('queues')}
          >
            <Layers size={18} />
            <span>Queues Manager</span>
          </a>
        </li>
        <li>
          <a
            className={`nav-item ${currentTab === 'jobs' ? 'active' : ''}`}
            onClick={() => onSelectTab('jobs')}
          >
            <Cpu size={18} />
            <span>Jobs Explorer</span>
            {queuedCount > 0 && (
              <span className="badge badge-QUEUED" style={{ marginLeft: 'auto', padding: '0.1rem 0.4rem' }}>
                {queuedCount}
              </span>
            )}
          </a>
        </li>
        <li>
          <a
            className={`nav-item ${currentTab === 'workers' ? 'active' : ''}`}
            onClick={() => onSelectTab('workers')}
          >
            <CpuIcon size={18} />
            <span>Worker Monitor</span>
          </a>
        </li>
        <li>
          <a
            className={`nav-item ${currentTab === 'dlq' ? 'active' : ''}`}
            onClick={() => onSelectTab('dlq')}
          >
            <AlertTriangle size={18} color={dlqCount > 0 ? '#ef4444' : undefined} />
            <span>Dead Letter Queue</span>
            {dlqCount > 0 && (
              <span className="badge badge-DEAD_LETTER" style={{ marginLeft: 'auto', padding: '0.1rem 0.4rem' }}>
                {dlqCount}
              </span>
            )}
          </a>
        </li>
      </ul>
    </aside>
  );
};
