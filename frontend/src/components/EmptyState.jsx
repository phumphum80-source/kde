import './EmptyState.css';

export function EmptyState({ date }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">⬡</div>
      <h2 className="empty-title">아직 오늘의 Discovery가 없어요</h2>
      <p className="empty-desc">
        {date
          ? `${date}의 피드를 찾을 수 없습니다.`
          : '오른쪽 상단의 "새로 수집" 버튼을 눌러 파이프라인을 실행해 보세요.'}
      </p>
    </div>
  );
}

export function ErrorState({ message }) {
  return (
    <div className="empty-state error">
      <div className="empty-icon">⚠</div>
      <h2 className="empty-title">불러오기 실패</h2>
      <p className="empty-desc">{message || '백엔드 서버가 실행 중인지 확인해 주세요.'}</p>
      <p className="empty-hint">
        <code>cd backend && source venv/bin/activate && python main.py</code>
      </p>
    </div>
  );
}

export function LoadingState() {
  return (
    <div className="empty-state">
      <div className="loading-grid">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="skeleton-card" style={{ animationDelay: `${i * 80}ms` }} />
        ))}
      </div>
    </div>
  );
}
