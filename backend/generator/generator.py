"""
KDE KDF Generator
Tech Spec Section 8 & Appendix A.5
역할: 선택된 콘텐츠를 Immutable Daily Feed Dataset으로 생성
Generator는 계산이나 분석을 수행하지 않는다.
Dataset은 생성 이후 변경하지 않는다.
"""
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.orm import Session
from database.models import Content, KDFFeed, FeedItem


class KDFGenerator:
    """
    Tech Spec Section 8
    하루 1개 Feed 생성. 이미 존재하면 기존 것 반환.
    """

    VERSION = "1.0"

    def __init__(self, session: Session):
        self.session = session

    def generate(self, selected_contents: List[Content], date_str: Optional[str] = None) -> Optional[KDFFeed]:
        """
        선택된 콘텐츠로 Daily KDF 생성.
        이미 해당 날짜 Feed가 있으면 기존 것 반환 (Immutability).
        """
        if date_str is None:
            date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # 하루 1개 - 이미 존재하면 반환
        existing = self.session.query(KDFFeed).filter(KDFFeed.date == date_str).first()
        if existing:
            print(f"[Generator] {date_str} Feed 이미 존재 (Immutable). 기존 Feed 반환.")
            return existing

        if not selected_contents:
            print("[Generator] 선택된 콘텐츠 없음. Feed 생성 불가.")
            return None

        # Feed 메타데이터 생성
        feed = KDFFeed(
            date=date_str,
            version=self.VERSION,
            item_count=len(selected_contents),
        )
        self.session.add(feed)
        self.session.flush()  # feed_id 획득

        # Feed 아이템 생성
        for idx, content in enumerate(selected_contents):
            reason = ""
            if content.ai_result:
                reason = content.ai_result.recommendation_reason or ""

            item = FeedItem(
                feed_id=feed.feed_id,
                content_id=content.id,
                order_index=idx,
                recommendation_reason=reason,
            )
            self.session.add(item)

        self.session.commit()
        print(f"[Generator] ✓ {date_str} KDF 생성 완료: {len(selected_contents)}개 아이템")
        return feed

    def get_today_feed(self) -> Optional[KDFFeed]:
        """오늘 날짜 Feed 조회"""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return self.session.query(KDFFeed).filter(KDFFeed.date == today).first()

    def get_feed_by_date(self, date_str: str) -> Optional[KDFFeed]:
        return self.session.query(KDFFeed).filter(KDFFeed.date == date_str).first()

    def list_feeds(self, limit: int = 30) -> list[KDFFeed]:
        """최근 Feed 목록"""
        return (
            self.session.query(KDFFeed)
            .order_by(KDFFeed.generated_at.desc())
            .limit(limit)
            .all()
        )
