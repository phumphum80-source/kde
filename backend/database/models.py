"""
KDE Database Models
Tech Spec Section 13 기반 SQLite 스키마 정의
"""
import uuid
import enum
from datetime import datetime
from sqlalchemy import (
    Column, String, Boolean, Float, Integer,
    DateTime, Enum, Text, ForeignKey, UniqueConstraint, create_engine, text
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()


# ─────────────────────────────────────────────
# ENUMS (Tech Spec Appendix B)
# ─────────────────────────────────────────────

class SourceType(str, enum.Enum):
    RSS = "RSS"
    YOUTUBE = "YOUTUBE"
    NEWSLETTER = "NEWSLETTER"
    BLOG = "BLOG"
    PODCAST = "PODCAST"
    WEBSITE = "WEBSITE"
    API = "API"
    DOCUMENT = "DOCUMENT"

class Priority(str, enum.Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class Reliability(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    OFFICIAL = "OFFICIAL"

class SourceHealth(str, enum.Enum):
    ACTIVE = "ACTIVE"
    WARNING = "WARNING"
    DISABLED = "DISABLED"

class ContentType(str, enum.Enum):
    ARTICLE = "ARTICLE"
    VIDEO = "VIDEO"
    AUDIO = "AUDIO"
    POST = "POST"
    DOCUMENT = "DOCUMENT"
    PAPER = "PAPER"

class Category(str, enum.Enum):
    AI = "AI"
    PROGRAMMING = "Programming"
    PRODUCTIVITY = "Productivity"
    PHILOSOPHY = "Philosophy"
    PSYCHOLOGY = "Psychology"
    SOCIAL_WELFARE = "SocialWelfare"
    BOOK = "Book"
    RESEARCH = "Research"
    OTHER = "Other"

class LearningSignalType(str, enum.Enum):
    EXPAND = "EXPAND"
    OPEN_ORIGINAL = "OPEN_ORIGINAL"
    OPEN_RELATED = "OPEN_RELATED"
    EXPORT = "EXPORT"
    NOT_INTERESTED = "NOT_INTERESTED"


# ─────────────────────────────────────────────
# MODELS
# ─────────────────────────────────────────────

class Source(Base):
    """정보원 (Source Registry) - Tech Spec Section 4"""
    __tablename__ = "sources"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False, unique=True)
    type = Column(Enum(SourceType), nullable=False)
    category = Column(Enum(Category), nullable=False, default=Category.OTHER)
    priority = Column(Enum(Priority), nullable=False, default=Priority.NORMAL)
    reliability = Column(Enum(Reliability), nullable=False, default=Reliability.MEDIUM)
    language = Column(String(10), nullable=False, default="en")
    url = Column(Text, nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    health = Column(Enum(SourceHealth), nullable=False, default=SourceHealth.ACTIVE)
    last_sync = Column(DateTime, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    contents = relationship("Content", back_populates="source")


class Content(Base):
    """수집된 콘텐츠 (Unified Content Model) - Tech Spec Section 5"""
    __tablename__ = "contents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id = Column(String(36), ForeignKey("sources.id"), nullable=False)
    title = Column(Text, nullable=False)
    body = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)           # max 1000자
    language = Column(String(10), nullable=False, default="en")
    published_at = Column(DateTime, nullable=True)
    url = Column(Text, nullable=False)
    content_type = Column(Enum(ContentType), nullable=False, default=ContentType.ARTICLE)
    collected_at = Column(DateTime, default=datetime.utcnow)

    source = relationship("Source", back_populates="contents")
    ai_result = relationship("AIResult", back_populates="content", uselist=False)
    feed_items = relationship("FeedItem", back_populates="content")
    learning_signals = relationship("LearningSignal", back_populates="content")

    __table_args__ = (UniqueConstraint("url", name="uq_content_url"),)


class AIResult(Base):
    """AI 분석 결과 - Tech Spec Section 5 & 6"""
    __tablename__ = "ai_results"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    content_id = Column(String(36), ForeignKey("contents.id"), nullable=False, unique=True)
    category = Column(Enum(Category), nullable=True)
    duplicate_group = Column(String(36), nullable=True)   # Nullable
    canonical_content_id = Column(String(36), nullable=True)
    translated_summary = Column(Text, nullable=True)       # max 2000자
    quality_score = Column(Float, nullable=True)           # 0.0 ~ 1.0
    relevance_score = Column(Float, nullable=True)         # 0.0 ~ 1.0
    confidence_score = Column(Float, nullable=True)        # 0.0 ~ 1.0
    recommendation_reason = Column(String(300), nullable=True)  # max 300자
    related_content_ids = Column(Text, nullable=True)      # JSON array string
    analyzed_at = Column(DateTime, default=datetime.utcnow)

    content = relationship("Content", back_populates="ai_result")


class KDFFeed(Base):
    """Daily Knowledge Discovery Feed - Tech Spec Section 8"""
    __tablename__ = "kdf_feed"

    feed_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    generated_at = Column(DateTime, default=datetime.utcnow)
    date = Column(String(10), nullable=False, unique=True)  # YYYY-MM-DD (하루 1개)
    version = Column(String(20), nullable=False, default="1.0")
    item_count = Column(Integer, nullable=False, default=0)

    items = relationship("FeedItem", back_populates="feed")


class FeedItem(Base):
    """Feed 내 개별 Discovery 아이템"""
    __tablename__ = "feed_items"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    feed_id = Column(String(36), ForeignKey("kdf_feed.feed_id"), nullable=False)
    content_id = Column(String(36), ForeignKey("contents.id"), nullable=False)
    order_index = Column(Integer, nullable=False)
    recommendation_reason = Column(String(300), nullable=True)

    feed = relationship("KDFFeed", back_populates="items")
    content = relationship("Content", back_populates="feed_items")


class LearningSignal(Base):
    """사용자 행동 기록 - Tech Spec Section 10"""
    __tablename__ = "learning_signals"

    signal_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    content_id = Column(String(36), ForeignKey("contents.id"), nullable=False)
    signal_type = Column(Enum(LearningSignalType), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    content = relationship("Content", back_populates="learning_signals")


# ─────────────────────────────────────────────
# DB ENGINE & SESSION
# ─────────────────────────────────────────────

def get_engine(db_path: str = "kde.db"):
    return create_engine(
        f"sqlite:///{db_path}",
        connect_args={
            "check_same_thread": False,
            "timeout": 30,
        },
    )

def init_db(db_path: str = "kde.db"):
    engine = get_engine(db_path)
    # WAL 모드: 읽기/쓰기 동시 접근 허용 (database locked 방지)
    with engine.connect() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL"))
        conn.execute(text("PRAGMA busy_timeout=30000"))
        conn.commit()
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()
