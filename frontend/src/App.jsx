import { useState, useMemo } from 'react';
import './App.css';
import Header from './components/Header';
import DiscoveryCard from './components/DiscoveryCard';
import Sidebar from './components/Sidebar';
import { EmptyState, ErrorState, LoadingState } from './components/EmptyState';
import { useFeed, useStats } from './hooks/useKDE';
import { api } from './utils/api';

export default function App() {
  const [activeCategory, setActiveCategory] = useState('전체');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [pipelineRunning, setPipelineRunning] = useState(false);
  const [pipelineMsg, setPipelineMsg] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const { feed, loading, error } = useFeed();
  const stats = useStats();

  // Category filter
  const filteredItems = useMemo(() => {
    if (!feed?.items) return [];
    return feed.items.filter(item => {
      const catMatch = activeCategory === '전체' || item.content?.category === activeCategory;
      const searchMatch = !searchQuery || (
        item.content?.title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        item.content?.summary?.toLowerCase().includes(searchQuery.toLowerCase())
      );
      return catMatch && searchMatch;
    });
  }, [feed, activeCategory, searchQuery]);

  const handleRunPipeline = async () => {
    setPipelineRunning(true);
    setPipelineMsg('');
    try {
      await api.runPipeline();
      setPipelineMsg('파이프라인 실행 중... 완료 후 새로고침하세요.');
      setTimeout(() => setPipelineMsg(''), 8000);
    } catch (e) {
      setPipelineMsg('실행 실패: ' + e.message);
    }
    setTimeout(() => setPipelineRunning(false), 3000);
  };

  return (
    <div className="app" id="app-root">
      {/* Header */}
      <Header
        stats={stats}
        activeCategory={activeCategory}
        onCategoryChange={setActiveCategory}
        onRunPipeline={handleRunPipeline}
        pipelineRunning={pipelineRunning}
      />

      {/* Pipeline toast */}
      {pipelineMsg && (
        <div className="pipeline-toast" role="status" aria-live="polite">
          <span className="toast-icon">⟳</span>
          {pipelineMsg}
        </div>
      )}

      {/* Main Layout */}
      <div className="app-body">
        <main className="feed-main" role="main">
          {/* Feed Header */}
          <div className="feed-header">
            <div className="feed-title-row">
              <div>
                <h2 className="feed-title">Today's Discovery</h2>
                {feed && (
                  <p className="feed-subtitle">
                    {feed.date} · {feed.item_count}개의 발견
                    {activeCategory !== '전체' && ` · ${activeCategory} 필터 중`}
                  </p>
                )}
              </div>

              {/* Search */}
              <div className="search-wrapper">
                <span className="search-icon">🔍</span>
                <input
                  type="search"
                  className="search-input"
                  placeholder="아티클 검색..."
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                  id="input-search"
                />
              </div>
            </div>

            {/* Source Management Link */}
            <button
              className="sources-toggle"
              onClick={() => setSidebarOpen(true)}
              id="btn-open-sources"
            >
              📡 소스 관리
            </button>
          </div>

          {/* Feed Content */}
          <div className="feed-content">
            {loading && <LoadingState />}
            {!loading && error && <ErrorState message={error} />}
            {!loading && !error && filteredItems.length === 0 && (
              <EmptyState />
            )}
            {!loading && !error && filteredItems.length > 0 && (
              <div className="cards-grid">
                {filteredItems.map((item, idx) => (
                  <DiscoveryCard key={item.id} item={item} index={idx} />
                ))}
              </div>
            )}
          </div>

          {/* Footer */}
          <footer className="feed-footer" role="contentinfo">
            <span className="footer-brand">⬡ KDE v1.0</span>
            <span className="footer-sep">·</span>
            <span>Knowledge Discovery Engine</span>
          </footer>
        </main>
      </div>

      {/* Sidebar */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
    </div>
  );
}
