import './Header.css';

const CATEGORIES = ['전체', 'AI', 'Programming', 'Productivity', 'Philosophy',
  'Psychology', 'SocialWelfare', 'Book', 'Research'];

export default function Header({ stats, activeCategory, onCategoryChange, onRunPipeline, pipelineRunning }) {
  const today = new Date().toLocaleDateString('ko-KR', {
    year: 'numeric', month: 'long', day: 'numeric', weekday: 'long'
  });

  return (
    <header className="kde-header" role="banner">
      <div className="header-top">
        <div className="brand">
          <span className="brand-mark">⬡</span>
          <div className="brand-text">
            <h1 className="brand-title">KDE</h1>
            <span className="brand-sub">Knowledge Discovery Engine</span>
          </div>
        </div>

        <div className="header-right">
          <div className="header-stats">
            {stats && (
              <>
                <div className="stat-item">
                  <span className="stat-val">{stats.total_feeds}</span>
                  <span className="stat-lbl">피드</span>
                </div>
                <div className="stat-divider" />
                <div className="stat-item">
                  <span className="stat-val">{stats.total_contents}</span>
                  <span className="stat-lbl">아티클</span>
                </div>
                <div className="stat-divider" />
                <div className="stat-item">
                  <span className="stat-val">{stats.active_sources}</span>
                  <span className="stat-lbl">소스</span>
                </div>
              </>
            )}
          </div>

          <button
            className={`pipeline-btn ${pipelineRunning ? 'running' : ''}`}
            onClick={onRunPipeline}
            disabled={pipelineRunning}
            id="btn-run-pipeline"
            title="수집 파이프라인 실행"
          >
            <span className="pipeline-icon">{pipelineRunning ? '⟳' : '▶'}</span>
            {pipelineRunning ? '수집 중...' : '새로 수집'}
          </button>
        </div>
      </div>

      <div className="header-date">{today}</div>

      {/* Category Filter */}
      <nav className="category-nav" role="navigation" aria-label="카테고리 필터">
        {CATEGORIES.map(cat => (
          <button
            key={cat}
            className={`cat-btn ${activeCategory === cat ? 'active' : ''}`}
            onClick={() => onCategoryChange(cat)}
            id={`cat-btn-${cat}`}
          >
            {cat}
          </button>
        ))}
      </nav>
    </header>
  );
}
