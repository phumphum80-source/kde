"""
KDE AI Processing Pipeline
Tech Spec Section 6 - AI Processing Pipeline
순서: Language Detection → Duplicate Detection → Translation → Summarization
      → Category Classification → Project Relevance → Quality Evaluation → Confidence Score
AI는 원본을 변경하지 않고, 새로운 사실을 생성하지 않는다. (Appendix F)
"""
import json
import hashlib
from datetime import datetime
from typing import Optional, List
from sqlalchemy.orm import Session
from database.models import Content, AIResult, Category
from ai.client import AIClient


SYSTEM_PROMPT = """You are a content analysis AI for a personal Knowledge Discovery Engine.
Your role is STRICTLY LIMITED to:
- Summarizing content accurately
- Translating content to Korean
- Classifying content into predefined categories  
- Evaluating content quality and relevance
- Detecting duplicate content

You MUST NEVER:
- Generate new facts or information
- Add speculation or opinions
- Change the original meaning
- Create promotional language

Always respond in the exact JSON format requested.
"""

PROJECT_CONTEXT = """
The user's interests and projects:
- AI/ML latest trends and research
- Software development and programming
- Philosophy and humanities
- Books and academic papers  
- Productivity and personal efficiency
- Social welfare field

KDE itself is a Knowledge Discovery Engine project built with Python + React.
"""


class AIPipeline:
    """
    Tech Spec 6.1 ~ 6.8 전체 파이프라인 구현
    각 단계 실패해도 전체 파이프라인이 중단되지 않음
    """

    def __init__(self, session: Session, client: AIClient):
        self.session = session
        self.client = client

    def _get_text_fingerprint(self, content: Content) -> str:
        """중복 감지용 텍스트 핑거프린트"""
        text = f"{content.title} {(content.body or '')[:500]}"
        return hashlib.md5(text.encode()).hexdigest()

    def analyze(self, content: Content) -> AIResult:
        """단일 콘텐츠 전체 분석"""

        # 이미 분석된 경우 스킵
        existing = self.session.query(AIResult).filter(
            AIResult.content_id == content.id
        ).first()
        if existing:
            return existing

        result = AIResult(content_id=content.id)

        # ── 6.1 Language Detection ─────────────────────
        lang = self._detect_language(content)
        detected_lang = lang
        needs_translation = detected_lang != "ko"

        # ── 6.2~6.8 Combined Analysis (API 호출 최소화) ──
        analysis = self._run_full_analysis(content, needs_translation)

        result.category = self._map_category(analysis.get("category", "Other"))
        result.quality_score = float(analysis.get("quality_score", 0.5))
        result.relevance_score = float(analysis.get("relevance_score", 0.3))
        result.confidence_score = float(analysis.get("confidence_score", 0.7))
        result.recommendation_reason = str(analysis.get("recommendation_reason", ""))[:300]

        # 번역 요약
        if needs_translation:
            result.translated_summary = str(analysis.get("korean_summary", ""))[:2000]

        # 콘텐츠에 요약 저장
        summary = analysis.get("summary", "")
        if summary:
            content.summary = str(summary)[:1000]

        self.session.add(result)
        return result

    def _detect_language(self, content: Content) -> str:
        """언어 감지 (langdetect 기반, 빠르고 무료)"""
        try:
            from langdetect import detect
            text = f"{content.title} {content.body or ''}"
            return detect(text[:500])
        except Exception:
            return content.language or "en"

    def _run_full_analysis(self, content: Content, needs_translation: bool) -> dict:
        """API 호출 1회로 모든 분석 수행 (비용 최적화)"""
        categories = [c.value for c in Category]
        body_preview = (content.body or "")[:2000]

        user_prompt = f"""Analyze the following content and return a JSON object.

Title: {content.title}
Body: {body_preview}

Return this exact JSON structure:
{{
  "summary": "3-4 sentence English summary of the content",
  "korean_summary": "{'3-4 sentence Korean summary' if needs_translation else 'N/A - content is already Korean'}",
  "category": "one of: {', '.join(categories)}",
  "quality_score": 0.0-1.0 (information density, originality, completeness),
  "relevance_score": 0.0-1.0 (relevance to user's interests: {PROJECT_CONTEXT[:200]}),
  "confidence_score": 0.0-1.0 (your confidence in this analysis),
  "recommendation_reason": "1-2 Korean sentences explaining why this is worth reading"
}}"""

        raw = self.client.chat(SYSTEM_PROMPT, user_prompt, json_mode=True)
        result = self.client.parse_json(raw)

        # 점수 범위 보정
        for score_key in ("quality_score", "relevance_score", "confidence_score"):
            if score_key in result:
                result[score_key] = max(0.0, min(1.0, float(result[score_key])))

        return result

    def _map_category(self, raw: str) -> Category:
        for cat in Category:
            if cat.value.lower() == raw.lower():
                return cat
        return Category.OTHER

    def run_batch(self, contents: list[Content]) -> list[AIResult]:
        """배치 분석. 각 항목 독립 실행."""
        results = []
        total = len(contents)
        for i, content in enumerate(contents):
            try:
                print(f"[AI] 분석 중 ({i+1}/{total}): {content.title[:50]}...")
                result = self.analyze(content)
                results.append(result)
            except Exception as e:
                print(f"[AI] 분석 실패 [{content.url}]: {e}")

        self.session.commit()
        print(f"[AI] {len(results)}/{total}건 분석 완료")
        return results

    def run_duplicate_detection(self, contents: list[Content]):
        """
        Tech Spec 6.2 - 내용 기반 중복 그룹 감지
        제목 유사도 기반으로 그룹핑 (API 비용 절약)
        """
        from difflib import SequenceMatcher
        import uuid as _uuid

        ai_results = {
            r.content_id: r
            for r in self.session.query(AIResult).filter(
                AIResult.content_id.in_([c.id for c in contents])
            ).all()
        }

        processed = []
        for i, content in enumerate(contents):
            for j, other in enumerate(processed):
                sim = SequenceMatcher(
                    None,
                    content.title.lower(),
                    other.title.lower()
                ).ratio()
                if sim >= 0.85:  # Appendix G: 0.90이나 제목만이라 살짝 낮게
                    # 같은 그룹으로 묶음
                    ai_r = ai_results.get(content.id)
                    ai_o = ai_results.get(other.id)
                    if ai_r and ai_o:
                        group_id = ai_o.duplicate_group or str(_uuid.uuid4())
                        ai_r.duplicate_group = group_id
                        ai_o.duplicate_group = group_id
                    break
            processed.append(content)

        self.session.commit()
        print(f"[AI] 중복 감지 완료")
