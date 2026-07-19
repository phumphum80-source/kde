"""
KDE FastAPI Backend
Tech Spec Section 12 - API Structure
Dashboard Renderer용 REST API
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timezone
from sqlalchemy.orm import Session, joinedload
from typing import Optional

from database.models import (
    init_db, get_session, get_engine,
    Content, AIResult, Source, KDFFeed, FeedItem,
    LearningSignal, LearningSignalType, Category
)
from learning.signals import LearningSignalRecorder
from export.export import ExportLayer
from generator.generator import KDFGenerator

# ── App Setup ──────────────────────────────────────────────
app = FastAPI(
    title="KDE API",
    description="Knowledge Discovery Engine - Dashboard API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# DB Engine (startup에 초기화)
_engine = None

def get_db():
    global _engine
    if _engine is None:
        _engine = init_db("kde.db")
    session = get_session(_engine)
    try:
        yield session
    finally:
        session.close()


# ── Pydantic Schemas ───────────────────────────────────────

class SourceSchema(BaseModel):
    id: str
    name: str
    type: str
    category: str
    priority: str
    reliability: str
    language: str
    enabled: bool
    health: str
    last_sync: Optional[datetime]

    class Config:
        from_attributes = True


class ContentSchema(BaseModel):
    id: str
    title: str
    summary: Optional[str]
    url: str
    language: str
    published_at: Optional[datetime]
    content_type: str
    source_name: Optional[str]
    source_type: Optional[str]
    category: Optional[str]
    quality_score: Optional[float]
    relevance_score: Optional[float]
    recommendation_reason: Optional[str]
    translated_summary: Optional[str]
    duplicate_group: Optional[str]
    related_content_ids: Optional[str]

    class Config:
        from_attributes = True


class FeedItemSchema(BaseModel):
    id: str
    content_id: str
    order_index: int
    recommendation_reason: Optional[str]
    content: Optional[ContentSchema]


class FeedSchema(BaseModel):
    feed_id: str
    date: str
    generated_at: datetime
    version: str
    item_count: int
    items: list[FeedItemSchema] = []


class SignalRequest(BaseModel):
    content_id: str
    signal_type: str  # EXPAND, OPEN_ORIGINAL, OPEN_RELATED, EXPORT, NOT_INTERESTED


class ExportRequest(BaseModel):
    content_id: str
    format: str = "json"  # json | markdown


# ── Helper ────────────────────────────────────────────────

def _content_to_schema(content: Content) -> ContentSchema:
    ai = content.ai_result
    return ContentSchema(
        id=content.id,
        title=content.title,
        summary=content.summary,
        url=content.url,
        language=content.language,
        published_at=content.published_at,
        content_type=content.content_type.value if content.content_type else "ARTICLE",
        source_name=content.source.name if content.source else None,
        source_type=content.source.type.value if content.source else None,
        category=ai.category.value if (ai and ai.category) else None,
        quality_score=ai.quality_score if ai else None,
        relevance_score=ai.relevance_score if ai else None,
        recommendation_reason=ai.recommendation_reason if ai else None,
        translated_summary=ai.translated_summary if ai else None,
        duplicate_group=ai.duplicate_group if ai else None,
        related_content_ids=ai.related_content_ids if ai else None,
    )


# ── Routes ────────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "KDE API v1.0", "status": "ok"}


@app.get("/api/health")
def health():
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


# ── Feed Endpoints ────────────────────────────────────────

@app.get("/api/feed/today", response_model=FeedSchema)
def get_today_feed(db: Session = Depends(get_db)):
    """오늘의 KDF 조회"""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    feed = (
        db.query(KDFFeed)
        .filter(KDFFeed.date == today)
        .first()
    )
    if not feed:
        raise HTTPException(status_code=404, detail="오늘의 피드가 아직 생성되지 않았습니다.")

    items = _get_feed_items(db, feed.feed_id)
    return FeedSchema(
        feed_id=feed.feed_id,
        date=feed.date,
        generated_at=feed.generated_at,
        version=feed.version,
        item_count=feed.item_count,
        items=items,
    )


@app.get("/api/feed/{date}", response_model=FeedSchema)
def get_feed_by_date(date: str, db: Session = Depends(get_db)):
    """날짜별 KDF 조회 (YYYY-MM-DD)"""
    feed = db.query(KDFFeed).filter(KDFFeed.date == date).first()
    if not feed:
        raise HTTPException(status_code=404, detail=f"{date} 피드를 찾을 수 없습니다.")

    items = _get_feed_items(db, feed.feed_id)
    return FeedSchema(
        feed_id=feed.feed_id,
        date=feed.date,
        generated_at=feed.generated_at,
        version=feed.version,
        item_count=feed.item_count,
        items=items,
    )


@app.get("/api/feeds", response_model=list[dict])
def list_feeds(limit: int = 30, db: Session = Depends(get_db)):
    """Feed 목록 (최근 순)"""
    feeds = (
        db.query(KDFFeed)
        .order_by(KDFFeed.generated_at.desc())
        .limit(limit)
        .all()
    )
    return [{"feed_id": f.feed_id, "date": f.date, "item_count": f.item_count,
             "generated_at": f.generated_at.isoformat()} for f in feeds]


def _get_feed_items(db: Session, feed_id: str) -> list[FeedItemSchema]:
    items = (
        db.query(FeedItem)
        .filter(FeedItem.feed_id == feed_id)
        .options(
            joinedload(FeedItem.content)
            .joinedload(Content.ai_result),
            joinedload(FeedItem.content)
            .joinedload(Content.source),
        )
        .order_by(FeedItem.order_index)
        .all()
    )
    return [
        FeedItemSchema(
            id=item.id,
            content_id=item.content_id,
            order_index=item.order_index,
            recommendation_reason=item.recommendation_reason,
            content=_content_to_schema(item.content) if item.content else None,
        )
        for item in items
    ]


# ── Content Endpoints ─────────────────────────────────────

@app.get("/api/content/{content_id}", response_model=ContentSchema)
def get_content(content_id: str, db: Session = Depends(get_db)):
    content = (
        db.query(Content)
        .options(joinedload(Content.ai_result), joinedload(Content.source))
        .filter(Content.id == content_id)
        .first()
    )
    if not content:
        raise HTTPException(status_code=404, detail="콘텐츠를 찾을 수 없습니다.")
    return _content_to_schema(content)


@app.get("/api/content/{content_id}/related", response_model=list[ContentSchema])
def get_related_content(content_id: str, db: Session = Depends(get_db)):
    """관련 콘텐츠 조회 (같은 Duplicate Group)"""
    content = db.query(Content).options(joinedload(Content.ai_result)).filter(
        Content.id == content_id
    ).first()
    if not content or not content.ai_result:
        return []

    group = content.ai_result.duplicate_group
    if not group:
        return []

    related = (
        db.query(Content)
        .join(AIResult, Content.id == AIResult.content_id)
        .options(joinedload(Content.ai_result), joinedload(Content.source))
        .filter(AIResult.duplicate_group == group, Content.id != content_id)
        .limit(5)
        .all()
    )
    return [_content_to_schema(c) for c in related]


# ── Source Endpoints ──────────────────────────────────────

@app.get("/api/sources", response_model=list[SourceSchema])
def list_sources(db: Session = Depends(get_db)):
    sources = db.query(Source).order_by(Source.priority.desc()).all()
    return [SourceSchema(
        id=s.id, name=s.name, type=s.type.value, category=s.category.value,
        priority=s.priority.value, reliability=s.reliability.value,
        language=s.language, enabled=s.enabled, health=s.health.value,
        last_sync=s.last_sync,
    ) for s in sources]


# ── Learning Signal Endpoints ─────────────────────────────

@app.post("/api/signal")
def record_signal(req: SignalRequest, db: Session = Depends(get_db)):
    """사용자 행동 기록 (Learning Signals)"""
    try:
        signal_type = LearningSignalType(req.signal_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"유효하지 않은 signal_type: {req.signal_type}")

    recorder = LearningSignalRecorder(db)
    recorder.record(req.content_id, signal_type)
    return {"status": "ok", "recorded": req.signal_type}


# ── Export Endpoints ──────────────────────────────────────

@app.post("/api/export")
def export_content(req: ExportRequest, db: Session = Depends(get_db)):
    """콘텐츠 Export (JSON | Markdown)"""
    content = (
        db.query(Content)
        .options(joinedload(Content.ai_result), joinedload(Content.source))
        .filter(Content.id == req.content_id)
        .first()
    )
    if not content:
        raise HTTPException(status_code=404, detail="콘텐츠를 찾을 수 없습니다.")

    # Learning Signal 기록
    recorder = LearningSignalRecorder(db)
    recorder.record(req.content_id, LearningSignalType.EXPORT)

    exporter = ExportLayer()
    result = exporter.export_content(content, req.format)
    return {"format": req.format, "data": result}


# ── Pipeline Trigger ──────────────────────────────────────

@app.post("/api/pipeline/run")
def trigger_pipeline(background_tasks: BackgroundTasks):
    """파이프라인 수동 실행 트리거"""
    def run():
        import sys, os
        # 파이프라인은 완전히 독립된 새 엔진 사용 (DB locked 방지)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from database.models import init_db, get_session
        from registry.registry import SourceRegistry, seed_default_sources
        from collector.collector import CollectorOrchestrator
        from normalizer.normalizer import Normalizer
        from ai.client import AIClient
        from ai.pipeline import AIPipeline
        from discovery.engine import DiscoveryEngine
        from generator.generator import KDFGenerator

        # 완전히 새로운 엔진 + 세션 생성
        pipeline_engine = init_db("kde.db")
        session = get_session(pipeline_engine)
        try:
            registry = SourceRegistry(session)
            seed_default_sources(session)

            orchestrator = CollectorOrchestrator(registry)
            raw_list = orchestrator.run()

            normalizer = Normalizer(session)
            contents = normalizer.normalize_batch(raw_list)

            if not contents:
                from database.models import Content, AIResult as AR
                analyzed_ids = {r.content_id for r in session.query(AR.content_id).all()}
                contents = session.query(Content).join(AR, Content.id == AR.content_id).all()

            from database.models import AIResult as AR2
            analyzed_ids = {r.content_id for r in session.query(AR2.content_id).all()}
            new_contents = [c for c in contents if c.id not in analyzed_ids]

            if new_contents:
                ai_client = AIClient()
                pipeline = AIPipeline(session, ai_client)
                pipeline.run_batch(new_contents)
                pipeline.run_duplicate_detection(new_contents)

            disc_engine = DiscoveryEngine(session)
            selected = disc_engine.discover()

            generator = KDFGenerator(session)
            generator.generate(selected)
        finally:
            session.close()
            pipeline_engine.dispose()

    background_tasks.add_task(run)
    return {"status": "pipeline started", "message": "수집 파이프라인이 백그라운드에서 실행 중입니다."}


# ── Stats Endpoint ────────────────────────────────────────

@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    """대시보드 통계"""
    total_contents = db.query(Content).count()
    total_feeds = db.query(KDFFeed).count()
    total_sources = db.query(Source).filter(Source.enabled == True).count()
    total_signals = db.query(LearningSignal).count()
    return {
        "total_contents": total_contents,
        "total_feeds": total_feeds,
        "active_sources": total_sources,
        "total_interactions": total_signals,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
