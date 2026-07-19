// API base URL
const BASE = 'http://localhost:8000/api';

async function apiFetch(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  // Feed
  getTodayFeed: ()            => apiFetch('/feed/today'),
  getFeedByDate: (date)       => apiFetch(`/feed/${date}`),
  listFeeds: ()               => apiFetch('/feeds'),

  // Content
  getContent: (id)            => apiFetch(`/content/${id}`),
  getRelated: (id)            => apiFetch(`/content/${id}/related`),

  // Sources
  listSources: ()             => apiFetch('/sources'),

  // Stats
  getStats: ()                => apiFetch('/stats'),

  // Signals
  signal: (contentId, type)   => apiFetch('/signal', {
    method: 'POST',
    body: JSON.stringify({ content_id: contentId, signal_type: type }),
  }),

  // Export
  exportContent: (contentId, format = 'json') => apiFetch('/export', {
    method: 'POST',
    body: JSON.stringify({ content_id: contentId, format }),
  }),

  // Pipeline
  runPipeline: ()             => apiFetch('/pipeline/run', { method: 'POST' }),
};
