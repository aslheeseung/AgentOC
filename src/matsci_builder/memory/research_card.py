"""Research Card 데이터 모델 및 매니저.

Research Card는 하나의 연구 질문을 추적하는 핵심 데이터 단위다.
PDCA 사이클의 상태, 가설, 이력을 모두 담고 있다.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from matsci_builder.memory.session_mem import SessionMemory


class HypothesisStatus(str, Enum):
    """가설 상태."""

    PROPOSED = "proposed"
    TESTING = "testing"
    CONFIRMED = "confirmed"
    PARTIAL = "partial"
    REJECTED = "rejected"
    REVISED = "revised"
    ARCHIVED = "archived"


@dataclass
class Hypothesis:
    """연구 가설.

    Attributes:
        id: 고유 ID
        statement: 가설 문장
        status: 상태
        evidence_for: 지지 증거
        evidence_against: 반대 증거
        success_criteria: 성공 기준
        confidence: 신뢰도 (0.0 ~ 1.0)
        created_at: 생성 시각
        updated_at: 수정 시각
    """

    id: str
    statement: str
    status: HypothesisStatus
    evidence_for: list[dict[str, Any]] = field(default_factory=list)
    evidence_against: list[dict[str, Any]] = field(default_factory=list)
    success_criteria: list[dict[str, Any]] = field(default_factory=list)
    confidence: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class PDCACycleRecord:
    """PDCA 사이클 이력 레코드.

    Attributes:
        id: 고유 ID
        card_id: Research Card ID
        cycle_number: 사이클 번호
        phase_data: 각 단계 결과
        compute_cost: GPU-hours
        started_at: 시작 시각
        completed_at: 완료 시각
    """

    id: str
    card_id: str
    cycle_number: int
    phase_data: dict[str, Any] = field(default_factory=dict)
    compute_cost: float = 0.0
    started_at: datetime | None = None
    completed_at: datetime | None = None


@dataclass
class SessionSummary:
    """세션 요약.

    Attributes:
        id: 고유 ID
        session_start: 세션 시작 시각
        session_end: 세션 종료 시각
        summary: LLM 생성 요약
        active_card_ids: 활성 카드 ID 목록
        key_decisions: 핵심 결정 사항
        next_steps: 다음 단계
    """

    id: str
    session_start: datetime
    session_end: datetime | None = None
    summary: str = ""
    active_card_ids: list[str] = field(default_factory=list)
    key_decisions: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)


@dataclass
class ResearchCard:
    """연구 카드.

    하나의 연구 질문을 추적하는 핵심 데이터 단위.

    Attributes:
        id: 고유 ID
        title: 연구 제목
        main_question: 연구 질문
        status: 상태 (active/completed/paused)
        current_phase: PDCA 현재 단계
        current_sub_phase: 서브 단계 (P1~A4)
        cycle_number: 현재 사이클 번호
        hypotheses: 가설 목록
        task_dag: DAG 직렬화
        cycles: PDCA 사이클 이력
        lessons_learned: 교훈
        created_at: 생성 시각
        updated_at: 수정 시각
        total_compute_cost: 총 GPU-hours
        tags: 태그
    """

    id: str
    title: str
    main_question: str
    status: str = "active"
    current_phase: str = "plan"
    current_sub_phase: str = "P1"
    cycle_number: int = 1
    hypotheses: list[Hypothesis] = field(default_factory=list)
    task_dag: dict[str, Any] | None = None
    cycles: list[PDCACycleRecord] = field(default_factory=list)
    lessons_learned: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    total_compute_cost: float = 0.0
    tags: list[str] = field(default_factory=list)


class ResearchCardManager:
    """Research Card CRUD + 비즈니스 로직.

    SessionMemory를 통해 Research Card를 관리한다.
    """

    def __init__(self, session_memory: SessionMemory) -> None:
        """ResearchCardManager를 초기화한다.

        Args:
            session_memory: Session Memory 인스턴스
        """
        self._session = session_memory

    async def create(self, title: str, question: str) -> ResearchCard:
        """새 Research Card를 생성한다.

        Args:
            title: 연구 제목
            question: 연구 질문

        Returns:
            생성된 ResearchCard
        """
        card = ResearchCard(
            id=str(uuid.uuid4()),
            title=title,
            main_question=question,
        )
        await self._session.save_card(card)
        return card

    async def get(self, card_id: str) -> ResearchCard | None:
        """Research Card를 조회한다.

        Args:
            card_id: 카드 ID

        Returns:
            ResearchCard 또는 None
        """
        return await self._session.get_card(card_id)

    async def get_active(self) -> list[ResearchCard]:
        """활성 Research Card 목록을 반환한다.

        Returns:
            active 상태 카드 리스트
        """
        return await self._session.get_active_cards()

    async def update_phase(self, card_id: str, phase: str, sub_phase: str) -> None:
        """Research Card의 PDCA phase를 업데이트한다.

        Args:
            card_id: 카드 ID
            phase: 새 phase (plan/do/check/act)
            sub_phase: 새 sub_phase (P1~A4)
        """
        await self._session.update_card_phase(card_id, phase, sub_phase)

    async def add_hypothesis(self, card_id: str, hypothesis: Hypothesis) -> None:
        """Research Card에 가설을 추가한다.

        Args:
            card_id: 카드 ID
            hypothesis: 추가할 가설
        """
        await self._session.save_hypothesis(hypothesis)

    async def complete(self, card_id: str) -> None:
        """Research Card를 완료 상태로 변경한다.

        Args:
            card_id: 카드 ID
        """
        card = await self._session.get_card(card_id)
        if card:
            card.status = "completed"
            card.updated_at = datetime.now()
            await self._session.save_card(card)

    async def pause(self, card_id: str) -> None:
        """Research Card를 일시 중지한다.

        Args:
            card_id: 카드 ID
        """
        card = await self._session.get_card(card_id)
        if card:
            card.status = "paused"
            card.updated_at = datetime.now()
            await self._session.save_card(card)

    async def resume(self, card_id: str) -> None:
        """Research Card를 재개한다.

        Args:
            card_id: 카드 ID
        """
        card = await self._session.get_card(card_id)
        if card:
            card.status = "active"
            card.updated_at = datetime.now()
            await self._session.save_card(card)
