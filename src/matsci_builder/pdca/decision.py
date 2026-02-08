"""PDCA Act 단계 의사결정 엔진.

Check 결과를 기반으로 다음 행동(COMPLETE/REFINE/RETHINK/PAUSE/ABORT)을 결정한다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import structlog

from matsci_builder.config.schema import PDCAConfig
from matsci_builder.memory.research_card import HypothesisStatus, ResearchCard

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# DecisionType
# ──────────────────────────────────────────────


class DecisionType(str, Enum):
    """의사결정 유형."""

    COMPLETE = "complete"
    REFINE = "refine"
    RETHINK = "rethink"
    PAUSE = "pause"
    ABORT = "abort"


# ──────────────────────────────────────────────
# Decision
# ──────────────────────────────────────────────


@dataclass
class Decision:
    """의사결정 결과.

    Attributes:
        type: 결정 유형
        reasoning: 판단 근거
        adjustments: REFINE 시 조정할 파라미터
        new_hypotheses: RETHINK 시 새 가설 후보
        confidence: 판단 확신도 (0~1)
    """

    type: DecisionType
    reasoning: str
    adjustments: dict[str, Any] | None = None
    new_hypotheses: list[str] | None = None
    confidence: float = 0.0


# ──────────────────────────────────────────────
# DecisionEngine
# ──────────────────────────────────────────────


class DecisionEngine:
    """PDCA Act 단계의 의사결정 엔진.

    가설 판정 결과를 분석하여 다음 행동을 결정한다.
    """

    def __init__(self, config: PDCAConfig) -> None:
        """DecisionEngine을 초기화한다.

        Args:
            config: PDCA 설정
        """
        self.config = config
        self._logger = logger.bind(component="decision_engine")

    def decide(self, card: ResearchCard) -> Decision:
        """Check 결과를 기반으로 의사결정한다.

        Args:
            card: Research Card (가설 판정 완료 상태)

        Returns:
            Decision
        """
        decision_type = self._auto_decide(card)

        reasoning = self._generate_reasoning(card, decision_type)
        confidence = self._calculate_confidence(card, decision_type)

        decision = Decision(
            type=decision_type,
            reasoning=reasoning,
            confidence=confidence,
        )

        self._logger.info(
            "decision_made",
            card_id=card.id,
            decision=decision_type.value,
            confidence=confidence,
        )
        return decision

    def _auto_decide(self, card: ResearchCard) -> DecisionType:
        """자동 판단 로직.

        Args:
            card: Research Card

        Returns:
            DecisionType
        """
        if not card.hypotheses:
            return DecisionType.PAUSE

        confirmed = [
            h for h in card.hypotheses
            if h.status == HypothesisStatus.CONFIRMED
        ]
        rejected = [
            h for h in card.hypotheses
            if h.status == HypothesisStatus.REJECTED
        ]
        partial = [
            h for h in card.hypotheses
            if h.status == HypothesisStatus.PARTIAL
        ]
        testing = [
            h for h in card.hypotheses
            if h.status == HypothesisStatus.TESTING
        ]

        if testing:
            return DecisionType.PAUSE

        if len(confirmed) == len(card.hypotheses):
            return DecisionType.COMPLETE

        if rejected and not confirmed and not partial:
            return DecisionType.RETHINK

        if partial or (confirmed and rejected):
            return DecisionType.REFINE

        return DecisionType.PAUSE

    def _generate_reasoning(
        self, card: ResearchCard, decision_type: DecisionType
    ) -> str:
        """판단 근거를 생성한다."""
        n_hyp = len(card.hypotheses)
        confirmed = sum(1 for h in card.hypotheses if h.status == HypothesisStatus.CONFIRMED)
        rejected = sum(1 for h in card.hypotheses if h.status == HypothesisStatus.REJECTED)
        partial = sum(1 for h in card.hypotheses if h.status == HypothesisStatus.PARTIAL)

        return (
            f"가설 {n_hyp}개 중 confirmed={confirmed}, "
            f"rejected={rejected}, partial={partial} → {decision_type.value}"
        )

    def _calculate_confidence(
        self, card: ResearchCard, decision_type: DecisionType
    ) -> float:
        """판단 확신도를 계산한다."""
        if not card.hypotheses:
            return 0.0

        if decision_type == DecisionType.COMPLETE:
            return 1.0

        if decision_type == DecisionType.RETHINK:
            return 0.8

        avg_conf = sum(h.confidence for h in card.hypotheses) / len(card.hypotheses)
        return round(avg_conf, 2)
