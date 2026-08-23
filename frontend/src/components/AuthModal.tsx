import React, { useState } from 'react';
import { Shield } from 'lucide-react';
import { authApi } from '../services/api';
import type { UserRole } from '../types';

interface AuthModalProps {
  onSuccess: (token: string, user: any) => void;
}

export const AuthModal: React.FC<AuthModalProps> = ({ onSuccess }) => {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('admin@codity.ai');
  const [password, setPassword] = useState('admin123');
  const [fullName, setFullName] = useState('System Admin');
  const [role, setRole] = useState<UserRole>('ADMIN');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (isLogin) {
        const data = await authApi.login(email, password);
        localStorage.setItem('token', data.access_token);
        onSuccess(data.access_token, data.user);
      } else {
        const data = await authApi.register(email, password, fullName, role);
        localStorage.setItem('token', data.access_token);
        onSuccess(data.access_token, data.user);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Authentication failed. Please check credentials.');
    } finally {
      setLoading(false);
    }
  };

  const setDemoUser = (userRole: UserRole) => {
    if (userRole === 'ADMIN') {
      setEmail('admin@codity.ai');
      setPassword('admin123');
      setFullName('System Admin');
      setRole('ADMIN');
    } else if (userRole === 'MEMBER') {
      setEmail('dev_member@codity.ai');
      setPassword('member123');
      setFullName('Dev Member');
      setRole('MEMBER');
    } else {
      setEmail('auditor_viewer@codity.ai');
      setPassword('viewer123');
      setFullName('Auditor Viewer');
      setRole('VIEWER');
    }
  };

  return (
    <div className="modal-overlay">
      <div className="modal-body">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.25rem' }}>
          <div style={{ padding: '0.5rem', borderRadius: '0.5rem', backgroundColor: 'rgba(59, 130, 246, 0.2)', color: '#3b82f6' }}>
            <Shield size={24} />
          </div>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Distributed Job Scheduler</h2>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Sign in or register to manage background worker queues</p>
          </div>
        </div>

        {error && (
          <div style={{ padding: '0.65rem 0.85rem', backgroundColor: 'rgba(239, 68, 68, 0.15)', border: '1px solid #ef4444', borderRadius: '0.5rem', color: '#f87171', fontSize: '0.825rem', marginBottom: '1rem' }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {!isLogin && (
            <div className="form-group">
              <label>Full Name</label>
              <input type="text" className="input-field" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
          )}

          <div className="form-group">
            <label>Email Address</label>
            <input type="email" className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>

          <div className="form-group">
            <label>Password</label>
            <input type="password" className="input-field" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </div>

          {!isLogin && (
            <div className="form-group">
              <label>Role (RBAC Demo)</label>
              <select className="input-field" value={role} onChange={(e) => setRole(e.target.value as UserRole)}>
                <option value="ADMIN">ADMIN (Full Control)</option>
                <option value="MEMBER">MEMBER (Create Jobs & Control Queues)</option>
                <option value="VIEWER">VIEWER (Read-Only Dashboard)</option>
              </select>
            </div>
          )}

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '0.5rem' }} disabled={loading}>
            {loading ? 'Processing...' : isLogin ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <div style={{ marginTop: '1.25rem', paddingTop: '1rem', borderTop: '1px solid var(--border-color)' }}>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>Quick Fill Demo Persona:</p>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => setDemoUser('ADMIN')}>Admin</button>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => setDemoUser('MEMBER')}>Member</button>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => setDemoUser('VIEWER')}>Viewer</button>
          </div>
        </div>

        <div style={{ marginTop: '1rem', textAlign: 'center', fontSize: '0.8rem' }}>
          <span style={{ color: 'var(--text-secondary)' }}>
            {isLogin ? "Don't have an account? " : "Already registered? "}
          </span>
          <button
            type="button"
            style={{ background: 'none', border: 'none', color: 'var(--primary)', cursor: 'pointer', fontWeight: 600 }}
            onClick={() => setIsLogin(!isLogin)}
          >
            {isLogin ? 'Register now' : 'Sign in'}
          </button>
        </div>
      </div>
    </div>
  );
};
