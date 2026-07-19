"""
KDE Learning Signals
Tech Spec Section 10
역할: 사용자 행동을 기록. V1에서는 저장만 수행.
Learning Signal은 콘텐츠 자체를 변경하지 않는다.
"""
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from database.models import LearningSignal, LearningSignalType


class LearningSignalRecorder:
    """사용자 행동 기록기. 저장만 수행한다."""

    def __init__(self, session: Session):
        self.session = session

    def record(self, content_id: str, signal_type: LearningSignalType) -> LearningSignal:
        signal = LearningSignal(
            content_id=content_id,
            signal_type=signal_type,
            timestamp=datetime.now(timezone.utc),
        )
        self.session.add(signal)
        self.session.commit()
        return signal

    def get_signals_for_content(self, content_id: str) -> list[LearningSignal]:
        return (
            self.session.query(LearningSignal)
            .filter(LearningSignal.content_id == content_id)
            .order_by(LearningSignal.timestamp.desc())
            .all()
        )

    def get_not_interested_ids(self) -> set[str]:
        """Not Interested 표시된 콘텐츠 ID 집합"""
        rows = (
            self.session.query(LearningSignal.content_id)
            .filter(LearningSignal.signal_type == LearningSignalType.NOT_INTERESTED)
            .all()
        )
        return {r[0] for r in rows}
