"""Agent 간 통신 메시지 프로토콜.

모든 Agent 간 통신은 AgentMessage를 통해 이루어진다.
메시지에는 발신자, 수신자, 행동, 파라미터, 결과 등이 포함된다.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class MessageStatus(str, Enum):
    """메시지 상태."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_HUMAN = "needs_human"


@dataclass
class AgentMessage:
    """Agent 간 통신 메시지.

    Attributes:
        sender: 발신 Agent 이름 (예: "planner", "mlip_runner")
        receiver: 수신 Agent 이름
        action: 요청 행동 (예: "run_md", "evaluate_model")
        payload: 행동 파라미터
        id: 고유 ID (자동 UUID)
        timestamp: 생성 시각 (자동)
        status: 메시지 상태 (기본: PENDING)
        result: 실행 결과 (실행 후 채워짐)
        artifacts: 생성된 파일 경로 목록
        error: 에러 메시지 (실패 시)
        parent_id: 부모 메시지 ID (응답 추적용)
        research_card_id: 관련 Research Card ID
    """

    # Required
    sender: str
    receiver: str
    action: str
    payload: dict[str, Any]

    # Auto-generated
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    status: MessageStatus = MessageStatus.PENDING

    # Result (실행 후 채워짐)
    result: Any = None
    artifacts: list[str] = field(default_factory=list)
    error: str | None = None

    # Tracking
    parent_id: str | None = None
    research_card_id: str | None = None

    def create_reply(
        self,
        sender: str,
        result: Any = None,
        artifacts: list[str] | None = None,
    ) -> AgentMessage:
        """이 메시지에 대한 응답 메시지를 생성한다.

        Args:
            sender: 응답을 보내는 Agent 이름
            result: 실행 결과
            artifacts: 생성된 파일 경로

        Returns:
            parent_id가 연결된 새 AgentMessage
        """
        return AgentMessage(
            sender=sender,
            receiver=self.sender,
            action=f"{self.action}_reply",
            payload={},
            status=MessageStatus.COMPLETED,
            result=result,
            artifacts=artifacts or [],
            parent_id=self.id,
            research_card_id=self.research_card_id,
        )

    def mark_completed(
        self,
        result: Any = None,
        artifacts: list[str] | None = None,
    ) -> None:
        """메시지를 완료 상태로 변경한다.

        Args:
            result: 실행 결과
            artifacts: 생성된 파일 경로
        """
        self.status = MessageStatus.COMPLETED
        self.result = result
        if artifacts:
            self.artifacts = artifacts

    def mark_failed(self, error: str) -> None:
        """메시지를 실패 상태로 변경한다.

        Args:
            error: 에러 메시지
        """
        self.status = MessageStatus.FAILED
        self.error = error

    def mark_in_progress(self) -> None:
        """메시지를 진행중 상태로 변경한다."""
        self.status = MessageStatus.IN_PROGRESS
