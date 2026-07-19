"""
KDE Collector
Tech Spec Section 3 & Appendix A.1
역할: Source 접근, 콘텐츠 수집, Retry 수행, Sync 기록
Collector는 데이터를 해석하지 않는다.
"""
import time
import feedparser
import requests
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass, field
from database.models import Source, SourceType, SourceHealth
from registry.registry import SourceRegistry


@dataclass
class RawContent:
    """Collector → Normalizer 전달 구조 (Appendix A.1)"""
    source_id: str
    source_type: str
    title: str
    content: str
    url: str
    author: str = ""
    published_at: Optional[datetime] = None
    language: str = ""
    metadata: dict = field(default_factory=dict)


class BaseCollector:
    """모든 Collector의 기반 클래스"""

    def collect(self, source: Source) -> list[RawContent]:
        raise NotImplementedError


import socket

class RSSCollector(BaseCollector):
    """RSS/Atom 피드 수집기"""

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (compatible; KDE/1.0; +https://kde.local)"
    }
    TIMEOUT = 15  # 소켓 타임아웃 (초)

    def collect(self, source: Source) -> list[RawContent]:
        try:
            # feedparser는 timeout 파라미터 미지원 → 소켓 타임아웃으로 처리
            old_timeout = socket.getdefaulttimeout()
            socket.setdefaulttimeout(self.TIMEOUT)
            try:
                feed = feedparser.parse(
                    source.url,
                    request_headers=self.HEADERS,
                    agent=self.HEADERS["User-Agent"],
                )
            finally:
                socket.setdefaulttimeout(old_timeout)


            # 접근 차단 처리
            status = getattr(feed, 'status', 200)
            if status in (403, 401, 404, 410):
                raise CollectorError(f"HTTP {status} — 접근 불가")

            results = []

            for entry in feed.entries[:30]:  # 최대 30개
                pub_date = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    pub_date = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                    pub_date = datetime(*entry.updated_parsed[:6])

                # last_sync 이후만 수집 (Incremental Collection)
                if source.last_sync and pub_date and pub_date < source.last_sync:
                    continue

                body = ""
                if hasattr(entry, "summary"):
                    body = entry.summary
                elif hasattr(entry, "content") and entry.content:
                    body = entry.content[0].get("value", "")

                raw = RawContent(
                    source_id=source.id,
                    source_type=source.type.value,
                    title=getattr(entry, "title", ""),
                    content=body,
                    url=getattr(entry, "link", ""),
                    author=getattr(entry, "author", ""),
                    published_at=pub_date,
                    language=source.language,
                    metadata={"feed_id": getattr(entry, "id", "")},
                )
                results.append(raw)

            return results

        except CollectorError:
            raise
        except Exception as e:
            raise CollectorError(f"RSS 수집 실패 [{source.url}]: {e}")


class CollectorError(Exception):
    pass


class CollectorOrchestrator:
    """
    모든 Source를 독립적으로 순회하며 수집.
    하나의 Source 실패가 전체에 영향 주지 않음 (Tech Spec 14.1)
    """

    MAX_RETRIES = 3

    def __init__(self, registry: SourceRegistry):
        self.registry = registry
        self._collectors = {
            SourceType.RSS: RSSCollector(),
            SourceType.BLOG: RSSCollector(),
            SourceType.NEWSLETTER: RSSCollector(),
        }

    def _get_collector(self, source: Source) -> Optional[BaseCollector]:
        return self._collectors.get(source.type)

    def run(self) -> list[RawContent]:
        """전체 수집 실행. 각 Source 독립 실행."""
        sources = self.registry.get_all_enabled()
        all_raw: list[RawContent] = []

        print(f"[Collector] {len(sources)}개 소스 수집 시작")

        for source in sources:
            collector = self._get_collector(source)
            if not collector:
                print(f"[Collector] 지원하지 않는 타입 건너뜀: {source.type} ({source.name})")
                continue

            success = False
            for attempt in range(1, self.MAX_RETRIES + 1):
                try:
                    raw_list = collector.collect(source)
                    self.registry.record_sync(source.id)
                    all_raw.extend(raw_list)
                    print(f"[Collector] ✓ {source.name}: {len(raw_list)}건 수집")
                    success = True
                    break
                except CollectorError as e:
                    print(f"[Collector] ✗ {source.name} 시도 {attempt}/{self.MAX_RETRIES}: {e}")
                    time.sleep(1 * attempt)

            if not success:
                self.registry.increment_retry(source.id, max_retries=self.MAX_RETRIES)
                print(f"[Collector] ⚠ {source.name} 수집 실패 → Health 업데이트")

        print(f"[Collector] 총 {len(all_raw)}건 수집 완료")
        return all_raw
