"""
KDE Pipeline Runner
전체 파이프라인을 순서대로 실행: Collect → Normalize → AI → Discover → Generate
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from database.models import init_db, get_session
from registry.registry import SourceRegistry, seed_default_sources
from collector.collector import CollectorOrchestrator
from normalizer.normalizer import Normalizer
from ai.client import AIClient
from ai.pipeline import AIPipeline
from discovery.engine import DiscoveryEngine
from generator.generator import KDFGenerator


def run_pipeline(force: bool = False):
    """전체 KDE 파이프라인 1회 실행"""
    print("=" * 60)
    print("  KDE Pipeline Starting...")
    print("=" * 60)

    # DB 초기화
    engine = init_db("kde.db")
    session = get_session(engine)

    try:
        # ── Step 0: Source Registry 초기화 ────────────────
        registry = SourceRegistry(session)
        seed_default_sources(session)

        # ── Step 1: Collect ───────────────────────────────
        print("\n[1/5] Collecting...")
        orchestrator = CollectorOrchestrator(registry)
        raw_list = orchestrator.run()

        # ── Step 2: Normalize ─────────────────────────────
        print("\n[2/5] Normalizing...")
        normalizer = Normalizer(session)
        contents = normalizer.normalize_batch(raw_list)

        if not contents:
            print("새로운 콘텐츠 없음. 이미 수집된 데이터로 Discovery 진행.")
            from database.models import Content, AIResult
            # AI 분석이 완료된 기존 콘텐츠 사용
            contents = (
                session.query(Content)
                .join(AIResult, Content.id == AIResult.content_id)
                .all()
            )

        # ── Step 3: AI Processing ─────────────────────────
        print("\n[3/5] AI Processing...")
        # AI 분석 안 된 것만 처리
        from database.models import AIResult
        analyzed_ids = {r.content_id for r in session.query(AIResult.content_id).all()}
        new_contents = [c for c in contents if c.id not in analyzed_ids]

        if new_contents:
            ai_client = AIClient()
            pipeline = AIPipeline(session, ai_client)
            pipeline.run_batch(new_contents)
            pipeline.run_duplicate_detection(new_contents)
        else:
            print("[AI] 분석할 새 콘텐츠 없음.")

        # ── Step 4: Discover ──────────────────────────────
        print("\n[4/5] Running Discovery Engine...")
        engine_disc = DiscoveryEngine(session)
        selected = engine_disc.discover()

        # ── Step 5: Generate KDF ──────────────────────────
        print("\n[5/5] Generating KDF...")
        generator = KDFGenerator(session)
        feed = generator.generate(selected)

        if feed:
            print(f"\n{'=' * 60}")
            print(f"  ✅ KDF 생성 완료: {feed.date} / {feed.item_count}개 아이템")
            print(f"{'=' * 60}")
        else:
            print("\n⚠ Feed 생성 실패 (콘텐츠 없음)")

    finally:
        session.close()


if __name__ == "__main__":
    run_pipeline()
