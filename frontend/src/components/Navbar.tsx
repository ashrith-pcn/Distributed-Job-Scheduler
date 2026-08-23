import React, { useState } from 'react';
import { RefreshCw, User as UserIcon, LogOut, Zap } from 'lucide-react';
import type { User } from '../types';
import { metricsApi } from '../services/api';

interface NavbarProps {
  user: User;
  onLogout: () => void;
  onRefresh: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ user, onLogout, onRefresh }) => {
  const [seeding, setSeeding] = useState(false);
  const [message, setMessage] = useState('');

  const handleSeedDemo = async () => {
    setSeeding(true);
    setMessage('');
    try {
      const res = await metricsApi.seedDemo();
      setMessage(res.message || 'Demo data seeded!');
      onRefresh();
      setTimeout(() => setMessage(''), 3000);
    } catch (err: any) {
      setMessage('Failed to seed demo data');
    } finally {
      setSeeding(false);
    }
  };

  return (
    <header className="header">
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
        <h1 className="header-title">E-Commerce Platform</h1>
        <span className="badge" style={{ backgroundColor: 'rgba(16, 185, 129, 0.15)', color: '#34d399' }}>Live System</span>
      </div>

      <div className="header-actions">
        {message && (
          <span style={{ fontSize: '0.8rem', color: '#34d399', fontWeight: 500 }}>{message}</span>
        )}

        <button className="btn btn-secondary btn-sm" onClick={handleSeedDemo} disabled={seeding}>
          <Zap size={14} color="#f59e0b" />
          {seeding ? 'Seeding...' : 'Seed Demo Data'}
        </button>

        <button className="btn btn-secondary btn-sm" onClick={onRefresh}>
          <RefreshCw size={14} />
          Refresh
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', borderLeft: '1px solid var(--border-color)', paddingLeft: '1rem' }}>
          <div className="badge badge-MEMBER" style={{ textTransform: 'capitalize' }}>
            <UserIcon size={12} style={{ marginRight: '4px' }} />
            {user.full_name}
          </div>
          <span className={`badge badge-${user.role}`}>{user.role}</span>

          <button className="btn btn-secondary btn-sm" onClick={onLogout} title="Log out">
            <LogOut size={14} />
          </button>
        </div>
      </div>
    </header>
  );
};
