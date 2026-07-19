import { useState, useEffect } from 'react';
import { useSources } from '../hooks/useKDE';
import './Sidebar.css';

export default function Sidebar({ isOpen, onClose }) {
  const sources = useSources();

  const healthCount = sources.reduce((acc, s) => {
    acc[s.health] = (acc[s.health] || 0) + 1;
    return acc;
  }, {});

  return (
    <>
      {isOpen && <div className="sidebar-overlay" onClick={onClose} />}
      <aside className={`sidebar ${isOpen ? 'open' : ''}`} role="complementary">
        <div className="sidebar-header">
          <h2 className="sidebar-title">Source 관리</h2>
          <button className="sidebar-close" onClick={onClose} id="btn-sidebar-close">✕</button>
        </div>

        {/* Health Summary */}
        <div className="health-summary">
          <div className="health-badge active">
            ● 활성 {healthCount.ACTIVE || 0}
          </div>
          <div className="health-badge warning">
            ⚠ 경고 {healthCount.WARNING || 0}
          </div>
          <div className="health-badge disabled">
            ✕ 비활성 {healthCount.DISABLED || 0}
          </div>
        </div>

        {/* Source List */}
        <ul className="source-list">
          {sources.map(s => (
            <li key={s.id} className={`source-item health-${s.health.toLowerCase()}`}>
              <div className="source-top-row">
                <span className="source-health-dot" />
                <span className="source-name">{s.name}</span>
              </div>
              <div className="source-meta">
                <span className="source-type-tag">{s.type}</span>
                <span className="source-priority-tag">{s.priority}</span>
                {s.last_sync && (
                  <span className="source-sync">
                    {new Date(s.last_sync).toLocaleDateString('ko-KR')}
                  </span>
                )}
              </div>
            </li>
          ))}
        </ul>
      </aside>
    </>
  );
}
