import { useState } from 'react';
import { api } from '../utils/api';
import { getCategoryStyle, getSourceIcon, formatDate } from '../utils/helpers';
import './DiscoveryCard.css';

export default function DiscoveryCard({ item, index }) {
  const [expanded, setExpanded] = useState(false);
  const [related, setRelated] = useState([]);
  const [relatedLoading, setRelatedLoading] = useState(false);
  const [dismissed, setDismissed] = useState(false);
  const [exported, setExported] = useState(false);

  if (!item?.content) return null;
  if (dismissed) return null;

  const c = item.content;
  const catStyle = getCategoryStyle(c.category);
  const icon = getSourceIcon(c.source_type);
  const summary = c.translated_summary || c.summary || '요약 정보가 없습니다.';

  const handleExpand = async () => {
    if (!expanded) {
      await api.signal(c.id, 'EXPAND').catch(() => {});
      if (!related.length) {
        setRelatedLoading(true);
        try {
          const rel = await api.getRelated(c.id);
          setRelated(rel);
        } catch (e) {}
        setRelatedLoading(false);
      }
    }
    setExpanded(!expanded);
  };

  const handleOriginal = (e) => {
    e.stopPropagation();
    api.signal(c.id, 'OPEN_ORIGINAL').catch(() => {});
    window.open(c.url, '_blank', 'noopener');
  };

  const handleNotInterested = (e) => {
    e.stopPropagation();
    api.signal(c.id, 'NOT_INTERESTED').catch(() => {});
    setDismissed(true);
  };

  const handleExport = async (e) => {
    e.stopPropagation();
    try {
      const result = await api.exportContent(c.id, 'markdown');
      await navigator.clipboard.writeText(result.data);
      setExported(true);
      setTimeout(() => setExported(false), 2500);
    } catch {}
  };

  return (
    <article
      className={`discovery-card ${expanded ? 'expanded' : ''}`}
      style={{ '--card-accent': catStyle.border, animationDelay: `${index * 60}ms` }}
      id={`card-${c.id}`}
    >
      {/* ── Card Header ───────────────────────── */}
      <div className="card-header" onClick={handleExpand} role="button" tabIndex={0}
        onKeyDown={e => e.key === 'Enter' && handleExpand()}>

        <div className="card-meta-row">
          <span className="source-badge" title={c.source_type}>
            {icon} {c.source_name}
          </span>
          <span className="category-badge" style={{
            background: catStyle.bg,
            color: catStyle.text,
            border: `1px solid ${catStyle.border}`,
          }}>
            {c.category || 'Other'}
          </span>
          <span className="date-label">{formatDate(c.published_at)}</span>
        </div>

        <h2 className="card-title">{c.title}</h2>

        {item.recommendation_reason && (
          <p className="recommendation-reason">
            <span className="reason-icon">✦</span>
            {item.recommendation_reason}
          </p>
        )}

        <div className="card-summary">{summary}</div>

        <div className="card-footer-row">
          <div className="scores">
            {c.relevance_score != null && (
              <span className="score-pill relevance">
                관련성 {Math.round(c.relevance_score * 100)}%
              </span>
            )}
            {c.quality_score != null && (
              <span className="score-pill quality">
                품질 {Math.round(c.quality_score * 100)}%
              </span>
            )}
          </div>
          <span className="expand-toggle">{expanded ? '접기 ↑' : '더 보기 ↓'}</span>
        </div>
      </div>

      {/* ── Expanded Content ───────────────────── */}
      {expanded && (
        <div className="card-expanded">
          {/* Key Points (Summary 재사용) */}
          <section className="expanded-section">
            <h3 className="section-label">핵심 내용</h3>
            <p className="expanded-text">{c.summary || summary}</p>
          </section>

          {/* Translation (원문이 영어인 경우) */}
          {c.translated_summary && c.language !== 'ko' && (
            <section className="expanded-section">
              <h3 className="section-label">한국어 요약</h3>
              <p className="expanded-text translation">{c.translated_summary}</p>
            </section>
          )}

          {/* Related Content */}
          <section className="expanded-section">
            <h3 className="section-label">관련 콘텐츠</h3>
            {relatedLoading && <p className="muted-text">불러오는 중...</p>}
            {!relatedLoading && related.length === 0 && (
              <p className="muted-text">관련 콘텐츠가 없습니다.</p>
            )}
            {!relatedLoading && related.length > 0 && (
              <ul className="related-list">
                {related.map(r => (
                  <li key={r.id} className="related-item">
                    <span className="related-icon">{getSourceIcon(r.source_type)}</span>
                    <a href={r.url} target="_blank" rel="noopener"
                       onClick={() => api.signal(r.id, 'OPEN_RELATED').catch(() => {})}>
                      {r.title}
                    </a>
                    <span className="related-source">{r.source_name}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Action Buttons */}
          <div className="action-row">
            <button className="btn btn-primary" onClick={handleOriginal} id={`btn-original-${c.id}`}>
              원문 보기 ↗
            </button>
            <button
              className={`btn btn-secondary ${exported ? 'success' : ''}`}
              onClick={handleExport}
              id={`btn-export-${c.id}`}
            >
              {exported ? '✓ 복사됨' : '클립보드 복사'}
            </button>
            <button className="btn btn-ghost" onClick={handleNotInterested} id={`btn-dismiss-${c.id}`}>
              관심 없음
            </button>
          </div>
        </div>
      )}
    </article>
  );
}
