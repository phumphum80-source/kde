"""
KDE Normalizer
Tech Spec Section 3 & Appendix A.2
역할: 다양한 Raw Content를 Unified Content 구조로 변환
Normalizer는 해석이나 분석을 수행하지 않는다.
"""
import re
from datetime import datetime
from typing import Optional, List
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from collector.collector import RawContent
from database.models import Content, ContentType, SourceType


def _strip_html(html: str) -> str:
    """HTML 태그 제거, 깔끔한 텍스트 추출"""
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:5000]  # 최대 5000자만 보존


def _infer_content_type(source_type: str) -> ContentType:
    mapping = {
        SourceType.YOUTUBE.value: ContentType.VIDEO,
        SourceType.PODCAST.value: ContentType.AUDIO,
        SourceType.DOCUMENT.value: ContentType.DOCUMENT,
    }
    return mapping.get(source_type, ContentType.ARTICLE)


class Normalizer:
    """
    RawContent → Unified Content(DB) 변환기
    Appendix A.2 Output 구조 준수
    """

    def __init__(self, session: Session):
        self.session = session

    def normalize(self, raw: RawContent) -> Optional[Content]:
        """
        RawContent를 DB Content 모델로 변환.
        URL 중복이면 None 반환 (기존 것 재사용).
        """
        if not raw.url or not raw.title:
            return None

        # 중복 URL 체크 (DB 유니크 제약)
        existing = self.session.query(Content).filter(Content.url == raw.url).first()
        if existing:
            return None

        body = _strip_html(raw.content)
        content = Content(
            source_id=raw.source_id,
            title=raw.title.strip()[:500],
            body=body,
            summary=None,  # AI 파이프라인에서 채움
            language=raw.language or "en",
            published_at=raw.published_at,
            url=raw.url,
            content_type=_infer_content_type(raw.source_type),
        )
        self.session.add(content)
        return content

    def normalize_batch(self, raw_list: list[RawContent]) -> list[Content]:
        """배치 정규화 및 DB 커밋"""
        normalized = []
        for raw in raw_list:
            try:
                content = self.normalize(raw)
                if content:
                    normalized.append(content)
            except Exception as e:
                print(f"[Normalizer] 정규화 실패 [{raw.url}]: {e}")

        if normalized:
            self.session.commit()

        print(f"[Normalizer] {len(normalized)}건 정규화 완료 (중복/실패 제외)")
        return normalized
