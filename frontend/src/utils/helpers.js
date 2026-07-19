// Category 색상 매핑
export const CATEGORY_COLORS = {
  AI:           { bg: 'rgba(59,130,246,0.15)',  text: '#60a5fa', border: 'rgba(59,130,246,0.3)'  },
  Programming:  { bg: 'rgba(16,185,129,0.15)', text: '#34d399', border: 'rgba(16,185,129,0.3)'  },
  Productivity: { bg: 'rgba(245,158,11,0.15)', text: '#fbbf24', border: 'rgba(245,158,11,0.3)'  },
  Philosophy:   { bg: 'rgba(139,92,246,0.15)', text: '#a78bfa', border: 'rgba(139,92,246,0.3)'  },
  Psychology:   { bg: 'rgba(236,72,153,0.15)', text: '#f472b6', border: 'rgba(236,72,153,0.3)'  },
  SocialWelfare:{ bg: 'rgba(6,182,212,0.15)',  text: '#22d3ee', border: 'rgba(6,182,212,0.3)'   },
  Book:         { bg: 'rgba(251,146,60,0.15)', text: '#fb923c', border: 'rgba(251,146,60,0.3)'  },
  Research:     { bg: 'rgba(99,102,241,0.15)', text: '#818cf8', border: 'rgba(99,102,241,0.3)'  },
  Other:        { bg: 'rgba(100,116,139,0.15)',text: '#94a3b8', border: 'rgba(100,116,139,0.3)' },
};

export const getCategoryStyle = (category) =>
  CATEGORY_COLORS[category] || CATEGORY_COLORS.Other;

// Source 타입 아이콘
export const SOURCE_ICONS = {
  RSS:         '📡',
  YOUTUBE:     '▶️',
  NEWSLETTER:  '📧',
  BLOG:        '✍️',
  PODCAST:     '🎙️',
  WEBSITE:     '🌐',
  API:         '⚡',
  DOCUMENT:    '📄',
};

export const getSourceIcon = (type) => SOURCE_ICONS[type] || '📰';

// 날짜 포맷
export const formatDate = (dateStr) => {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  const now = new Date();
  const diffMs = now - d;
  const diffH = Math.floor(diffMs / 3600000);
  const diffD = Math.floor(diffMs / 86400000);

  if (diffH < 1) return '방금 전';
  if (diffH < 24) return `${diffH}시간 전`;
  if (diffD < 7) return `${diffD}일 전`;
  return d.toLocaleDateString('ko-KR', { month: 'short', day: 'numeric' });
};

// 점수 → 레벨
export const qualityLevel = (score) => {
  if (score >= 0.8) return { label: '고품질', color: '#10b981' };
  if (score >= 0.6) return { label: '양호', color: '#f59e0b' };
  return { label: '보통', color: '#6b7280' };
};
