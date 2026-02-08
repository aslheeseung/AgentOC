"""PDCA 사이클 상태 머신.

16개 SubPhase(P1~A4) 간 전이를 관리하고,
사람 확인(human checkpoint), 자동 진행, 종료 조건을 판단한다.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

import structlog

from matsci_builder.config.schema import PDCAConfig
from matsci_builder.memory.research_card import HypothesisStatus, ResearchCard

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# Enums
# ──────────────────────────────────────────────


class PDCAPhase(str, Enum):
    """PDCA 4단계."""

    PLAN = "plan"
    DO = "do"
    CHECK = "check"
    ACT = "act"


class PDCASubPhase(str, Enum):
    """PDCA 16개 서브페이즈."""

    P1_DECOMPOSE = "P1"
    P2_HYPOTHESIZE = "P2"
    P3_DESIGN = "P3"
    P4_CRITERIA = "P4"
    D1_SETUP = "D1"
    D2_EXECUTE = "D2"
    D3_MONITOR = "D3"
    D4_COLLECT = "D4"
    C1_VALIDATE = "C1"
    C2_TEST = "C2"
    C3_COMPARE = "C3"
    C4_CONVERGENCE = "C4"
    A1_INTERPRET = "A1"
    A2_DECIDE = "A2"
    A3_ADJUST = "A3"
    A4_LEARN = "A4"


# ──────────────────────────────────────────────
# Errors
# ──────────────────────────────────────────────


class PDCAError(Exception):
    """PDCA 엔진 에러 기본 클래스."""


class MaxIterationsExceeded(PDCAError):
    """최대 반복 횟수 초과."""

    def __init__(self, card_id: str, cycle_number: int) -> None:
        self.card_id = card_id
        self.cycle_number = cycle_number
        super().__init__(
            f"최대 반복 횟수 초과: card={card_id}, cycle={cycle_number}"
        )


# ──────────────────────────────────────────────
# Actions 매핑
# ──────────────────────────────────────────────

_ACTIONS: dict[str, str] = {
    "P1": "decompose",
    "P2": "hypothesize",
    "P3": "design",
    "P4": "criteria",
    "D1": "setup",
    "D2": "execute",
    "D3": "monitor",
    "D4": "collect",
    "C1": "validate",
    "C2": "test",
    "C3": "compare",
    "C4": "convergence",
    "A1": "interpret",
    "A2": "decision",
    "A3": "adjust",
    "A4": "learn",
}


# ──────────────────────────────────────────────
# PDCACycleEngine
# ──────────────────────────────────────────────


class PDCACycleEngine:
    """PDCA 사이클 상태 머신.

    16개 SubPhase 간 전이를 관리한다.
    A4 → P1 전이 시 새 사이클이 시작된다.
    """

    TRANSITIONS: dict[str, str] = {
        "P1": "P2",
        "P2": "P3",
        "P3": "P4",
        "P4": "D1",
        "D1": "D2",
        "D2": "D3",
        "D3": "D4",
        "D4": "C1",
        "C1": "C2",
        "C2": "C3",
        "C3": "C4",
        "C4": "A1",
        "A1": "A2",
        "A2": "A3",
        "A3": "A4",
        "A4": "P1",
    }

    def __init__(self, config: PDCAConfig) -> None:
        """PDCACycleEngine을 초기화한다.

        Args:
            config: PDCA 설정
        """
        self.config = config
        self._logger = logger.bind(component="pdca_engine")

    def advance(self, card: ResearchCard) -> str:
        """다음 서브페이즈로 전진한다.

        Args:
            card: Research Card (현재 서브페이즈가 반영됨)

        Returns:
            새 서브페이즈 문자열

        Raises:
            MaxIterationsExceeded: 최대 반복 초과 시
        """
        current = card.current_sub_phase
        next_sub = self.TRANSITIONS[current]

        if next_sub == "P1":
            card.cycle_number += 1
            if card.cycle_number > self.config.max_iterations:
                raise MaxIterationsExceeded(card.id, card.cycle_number)

        card.current_sub_phase = next_sub
        card.current_phase = self._sub_to_phase(next_sub)
        card.updated_at = datetime.now()

        self._logger.info(
            "phase_advanced",
            card_id=card.id,
            from_sub=current,
            to_sub=next_sub,
            cycle=card.cycle_number,
        )
        return next_sub

    def needs_human(self, sub_phase: str) -> bool:
        """이 시점에서 연구자 확인이 필요한지 판단한다.

        Args:
            sub_phase: 서브페이즈 (예: "P2", "A2")

        Returns:
            확인 필요 시 True
        """
        phase = self._sub_to_phase(sub_phase)
        action = self._sub_to_action(sub_phase)
        checkpoint = f"{phase}.{action}"
        return checkpoint in self.config.human_checkpoints

    def can_auto_advance(self, sub_phase: str) -> bool:
        """자동 모드에서 이 단계를 자동 진행 가능한지 판단한다.

        Args:
            sub_phase: 서브페이즈

        Returns:
            자동 진행 가능 시 True
        """
        if self.config.auto_mode:
            return not self.needs_human(sub_phase)
        return False

    def should_terminate(self, card: ResearchCard) -> bool:
        """사이클을 종료해야 하는지 판단한다.

        Args:
            card: Research Card

        Returns:
            종료해야 하면 True
        """
        if card.cycle_number > self.config.max_iterations:
            return True

        active_statuses = {HypothesisStatus.PROPOSED.value, HypothesisStatus.TESTING.value}
        active = [
            h for h in card.hypotheses
            if h.status.value in active_statuses
        ]
        return len(card.hypotheses) > 0 and len(active) == 0

    @staticmethod
    def _sub_to_phase(sub_phase: str) -> str:
        """서브페이즈를 페이즈로 매핑한다.

        Args:
            sub_phase: "P1", "D2" 등

        Returns:
            "plan", "do", "check", "act"
        """
        prefix = sub_phase[0]
        return {"P": "plan", "D": "do", "C": "check", "A": "act"}[prefix]

    @staticmethod
    def _sub_to_action(sub_phase: str) -> str:
        """서브페이즈를 액션 이름으로 매핑한다.

        Args:
            sub_phase: "P1", "D2" 등

        Returns:
            액션 이름 (예: "decompose", "execute")
        """
        return _ACTIONS[sub_phase]
