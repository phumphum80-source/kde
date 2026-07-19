"""
Source Registry
Tech Spec Section 4 - Source Registry 관리 모듈
"""
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from database.models import Source, SourceType, Priority, Reliability, SourceHealth, Category


class SourceRegistry:
    """모든 정보원(Source)의 메타데이터를 관리한다."""

    def __init__(self, session: Session):
        self.session = session

    def get_all_enabled(self) -> list[Source]:
        """수집 가능한 모든 활성 소스 반환"""
        return (
            self.session.query(Source)
            .filter(Source.enabled == True, Source.health != SourceHealth.DISABLED)
            .order_by(Source.priority.desc())
            .all()
        )

    def get_by_id(self, source_id: str) -> Optional[Source]:
        return self.session.query(Source).filter(Source.id == source_id).first()

    def register(self, name: str, url: str, source_type: SourceType,
                 category: Category = Category.OTHER,
                 priority: Priority = Priority.NORMAL,
                 reliability: Reliability = Reliability.MEDIUM,
                 language: str = "en") -> Source:
        """새 정보원 등록"""
        existing = self.session.query(Source).filter(Source.name == name).first()
        if existing:
            return existing

        source = Source(
            name=name,
            url=url,
            type=source_type,
            category=category,
            priority=priority,
            reliability=reliability,
            language=language,
            enabled=True,
            health=SourceHealth.ACTIVE,
        )
        self.session.add(source)
        self.session.commit()
        return source

    def update_health(self, source_id: str, health: SourceHealth):
        source = self.get_by_id(source_id)
        if source:
            source.health = health
            if health == SourceHealth.DISABLED:
                source.enabled = False
            self.session.commit()

    def record_sync(self, source_id: str):
        source = self.get_by_id(source_id)
        if source:
            source.last_sync = datetime.utcnow()
            source.retry_count = 0
            source.health = SourceHealth.ACTIVE
            self.session.commit()

    def increment_retry(self, source_id: str, max_retries: int = 3):
        """Failure Policy: retry → warning → disabled"""
        source = self.get_by_id(source_id)
        if not source:
            return
        source.retry_count += 1
        if source.retry_count >= max_retries:
            source.health = SourceHealth.DISABLED
            source.enabled = False
        elif source.retry_count >= max_retries // 2 + 1:
            source.health = SourceHealth.WARNING
        self.session.commit()


def seed_default_sources(session: Session):
    """
    기본 정보원 등록 (실제 수집 가능한 소스만)
    Nyx의 관심사: AI, 개발, 철학, 인문, 생산성, 사회복지, 도서, 논문
    """
    registry = SourceRegistry(session)

    sources = [
        # ── AI ───────────────────────────────────────────
        dict(name="Google DeepMind Blog", url="https://deepmind.google/blog/rss.xml",
             source_type=SourceType.RSS, category=Category.AI,
             priority=Priority.CRITICAL, reliability=Reliability.OFFICIAL, language="en"),
        dict(name="Hugging Face Blog", url="https://huggingface.co/blog/feed.xml",
             source_type=SourceType.RSS, category=Category.AI,
             priority=Priority.HIGH, reliability=Reliability.HIGH, language="en"),
        dict(name="MIT Technology Review", url="https://www.technologyreview.com/feed/",
             source_type=SourceType.RSS, category=Category.AI,
             priority=Priority.NORMAL, reliability=Reliability.HIGH, language="en"),

        # ── Programming ─────────────────────────────────
        dict(name="Hacker News", url="https://news.ycombinator.com/rss",
             source_type=SourceType.RSS, category=Category.PROGRAMMING,
             priority=Priority.HIGH, reliability=Reliability.MEDIUM, language="en"),
        dict(name="Dev.to", url="https://dev.to/feed",
             source_type=SourceType.RSS, category=Category.PROGRAMMING,
             priority=Priority.NORMAL, reliability=Reliability.MEDIUM, language="en"),

        # ── Philosophy & Books ───────────────────────────
        dict(name="The Marginalian", url="https://www.themarginalian.org/feed/",
             source_type=SourceType.RSS, category=Category.PHILOSOPHY,
             priority=Priority.NORMAL, reliability=Reliability.HIGH, language="en"),
    ]

    added = 0
    for s in sources:
        result = registry.register(**s)
        if result:
            added += 1

    print(f"[Registry] {len(sources)}개 소스 등록 확인 완료")

