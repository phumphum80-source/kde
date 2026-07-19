"""
KDE Adaptive Discovery Engine
Tech Spec Section 7 & Appendix E
역할: AI 분석 결과를 바탕으로 오늘의 Discovery 선정.
선택(Selection)만 수행. 저장/수정 없음.

Ranking Weights (Appendix E):
  Project Relevance : 35%
  Quality Score     : 30%
  Source Priority   : 15%
  Reliability       : 10%
  Published Date    : 10%
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, List
from collections import defaultdict
from sqlalchemy.orm import Session, joinedload
from database.models import (
    Content, AIResult, Source,
    Category, Priority, Reliability, SourceHealth
)


# ── 가중치 (Appendix E) ──────────────────────────────────────
WEIGHTS = {
    "relevance": 0.35,
    "quality":   0.30,
    "priority":  0.15,
    "reliability": 0.10,
    "freshness": 0.10,
}

PRIORITY_SCORE = {
    Priority.CRITICAL: 1.0,
    Priority.HIGH:     0.75,
    Priority.NORMAL:   0.5,
    Priority.LOW:      0.25,
}

RELIABILITY_SCORE = {
    Reliability.OFFICIAL: 1.0,
    Reliability.HIGH:     0.75,
    Reliability.MEDIUM:   0.5,
    Reliability.LOW:      0.25,
}

FEED_LIMIT = 20          # Appendix G
MIN_QUALITY = 0.40       # Appendix G
MIN_RELEVANCE = 0.30     # Appendix G
MAX_SAME_CATEGORY = 5    # Diversity Rule (Tech Spec 7)
MAX_RELATED = 5          # Appendix G


def _freshness_score(published_at: Optional[datetime]) -> float:
    """최신성 점수: 1일 이내=1.0, 7일=0.5, 30일=0.0"""
    if not published_at:
        return 0.3
    now = datetime.now(timezone.utc)
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=timezone.utc)
    age_days = (now - published_at).days
    if age_days <= 1:
        return 1.0
    elif age_days <= 7:
        return 1.0 - (age_days - 1) * (0.5 / 6)
    elif age_days <= 30:
        return 0.5 - (age_days - 7) * (0.5 / 23)
    return 0.0


def _rank_score(content: Content, ai: AIResult, source: Source) -> float:
    """최종 랭킹 점수 계산 (Appendix E)"""
    r = ai.relevance_score or 0.0
    q = ai.quality_score or 0.0
    p = PRIORITY_SCORE.get(source.priority, 0.5)
    rel = RELIABILITY_SCORE.get(source.reliability, 0.5)
    f = _freshness_score(content.published_at)

    return (
        r   * WEIGHTS["relevance"] +
        q   * WEIGHTS["quality"]   +
        p   * WEIGHTS["priority"]  +
        rel * WEIGHTS["reliability"] +
        f   * WEIGHTS["freshness"]
    )


class DiscoveryEngine:
    """
    Tech Spec Section 7
    Evaluation Order: Disabled → Duplicate → Quality → Relevance → Priority → Diversity → Rank → Select
    """

    def __init__(self, session: Session):
        self.session = session

    def discover(self, days_back: int = 3) -> list[Content]:
        """오늘의 Discovery 콘텐츠 선정 (최대 20개)"""

        cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)

        # Step 1: 후보 콘텐츠 로드 (Disabled Source 제외)
        candidates = (
            self.session.query(Content)
            .join(AIResult, Content.id == AIResult.content_id)
            .join(Source, Content.source_id == Source.id)
            .filter(Source.enabled == True)
            .filter(Source.health != SourceHealth.DISABLED)
            .options(joinedload(Content.ai_result), joinedload(Content.source))
            .all()
        )

        if not candidates:
            print("[Discovery] 후보 콘텐츠 없음")
            return []

        # Step 2: Duplicate 제거 (그룹당 대표 1개)
        seen_groups = set()
        deduped = []
        for c in candidates:
            ai = c.ai_result
            if not ai:
                continue
            group = ai.duplicate_group
            if group:
                if group in seen_groups:
                    continue
                seen_groups.add(group)
            deduped.append(c)

        # Step 3: Quality & Relevance 필터
        filtered = [
            c for c in deduped
            if (c.ai_result.quality_score or 0) >= MIN_QUALITY
            and (c.ai_result.relevance_score or 0) >= MIN_RELEVANCE
        ]

        # Step 4: 점수 계산 및 정렬
        scored = []
        for c in filtered:
            ai = c.ai_result
            source = c.source
            score = _rank_score(c, ai, source)
            scored.append((score, c))

        scored.sort(key=lambda x: x[0], reverse=True)

        # Step 5: Diversity 보정 (카테고리 편중 방지)
        selected = []
        category_count = defaultdict(int)
        for score, content in scored:
            cat = content.ai_result.category or Category.OTHER
            if category_count[cat] >= MAX_SAME_CATEGORY:
                continue
            selected.append(content)
            category_count[cat] += 1
            if len(selected) >= FEED_LIMIT:
                break

        print(f"[Discovery] {len(candidates)}개 후보 → {len(selected)}개 선정")
        return selected
