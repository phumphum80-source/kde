"""
KDE Export Layer
Tech Spec Section 11 & Appendix A.7
역할: Discovery를 외부 시스템에서 사용 가능한 형태로 변환.
Export는 원본을 수정하지 않는다.
지원 형식: Markdown, JSON (확장 가능)
"""
import json
from datetime import datetime
from typing import Optional, List
from database.models import Content, AIResult


class ExportPayload:
    """Export 출력 구조 (Tech Spec 11)"""
    def __init__(self, content: Content, ai: Optional[AIResult]):
        self.title = content.title
        self.summary = (ai and ai.translated_summary) or content.summary or ""
        self.recommendation = (ai and ai.recommendation_reason) or ""
        self.source = content.source.name if content.source else ""
        self.source_type = content.content_type.value if content.content_type else ""
        self.url = content.url
        self.published_date = content.published_at.isoformat() if content.published_at else ""
        self.category = (ai and ai.category.value) if (ai and ai.category) else ""

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "summary": self.summary,
            "recommendation": self.recommendation,
            "source": self.source,
            "source_type": self.source_type,
            "url": self.url,
            "published_date": self.published_date,
            "category": self.category,
        }

    def to_markdown(self) -> str:
        lines = [
            f"# {self.title}",
            f"",
            f"**출처**: {self.source} ({self.source_type})",
            f"**날짜**: {self.published_date}",
            f"**카테고리**: {self.category}",
            f"**링크**: {self.url}",
            f"",
            f"## 요약",
            f"{self.summary}",
            f"",
            f"## 추천 이유",
            f"{self.recommendation}",
            f"",
            f"---",
            f"*Exported by KDE (Knowledge Discovery Engine)*",
        ]
        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class ExportLayer:
    """Export 생성. Generator와 독립적으로 동작."""

    def export_content(self, content: Content, fmt: str = "json") -> str:
        ai = content.ai_result
        payload = ExportPayload(content, ai)
        if fmt == "markdown":
            return payload.to_markdown()
        return payload.to_json()

    def export_feed(self, contents: list[Content], fmt: str = "json") -> str:
        """피드 전체 Export"""
        if fmt == "markdown":
            parts = [self.export_content(c, "markdown") for c in contents]
            return "\n\n".join(parts)

        items = [ExportPayload(c, c.ai_result).to_dict() for c in contents]
        return json.dumps({
            "exported_at": datetime.utcnow().isoformat(),
            "count": len(items),
            "items": items,
        }, ensure_ascii=False, indent=2)
