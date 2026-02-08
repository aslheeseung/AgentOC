"""가설 라이프사이클 관리.

가설 제안, 테스팅, 증거 수집, 판정, 수정 과정을 관리한다.
SuccessCriterion으로 자동 판정을 지원한다.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import structlog

from matsci_builder.memory.research_card import Hypothesis, HypothesisStatus
from matsci_builder.memory.session_mem import SessionMemory

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# SuccessCriterion
# ──────────────────────────────────────────────


@dataclass
class SuccessCriterion:
    """가설 성공 기준.

    Attributes:
        metric: 평가 지표 이름 (예: "thermal_conductivity")
        target: 목표값
        tolerance: 허용 오차 (예: "5%", "10 meV/atom")
        comparator: 비교 방식 ("within", "less_than", "greater_than")
        source: 출처 (예: "literature", "experiment")
    """

    metric: str
    target: float
    tolerance: str = "5%"
    comparator: str = "within"
    source: str | None = None

    def evaluate(self, actual_value: float) -> bool:
        """실제 값이 기준을 만족하는지 판정한다.

        Args:
            actual_value: 실제 측정값

        Returns:
            기준 충족 시 True
        """
        if self.comparator == "less_than":
            return actual_value < self.target

        if self.comparator == "greater_than":
            return actual_value > self.target

        # "within" 비교: tolerance 해석
        tol_value = self._parse_tolerance()
        return abs(actual_value - self.target) <= tol_value

    def _parse_tolerance(self) -> float:
        """tolerance 문자열을 절대값으로 변환한다.

        Returns:
            절대 허용 오차 값
        """
        stripped = self.tolerance.strip()
        if stripped.endswith("%"):
            percent = float(stripped[:-1])
            return abs(self.target) * (percent / 100.0)

        # 숫자 부분만 추출 (예: "10 meV/atom" → 10.0)
        match = re.match(r"([0-9.]+)", stripped)
        if match:
            return float(match.group(1))

        return 0.0


# ──────────────────────────────────────────────
# HypothesisManager
# ──────────────────────────────────────────────


class HypothesisManager:
    """가설 라이프사이클 관리.

    가설 제안 → 테스팅 → 증거 수집 → 판정 → 수정 과정을 관리한다.
    """

    def __init__(self, session_memory: SessionMemory | None = None) -> None:
        """HypothesisManager를 초기화한다.

        Args:
            session_memory: 가설 영구 저장용 (선택)
        """
        self._session_mem = session_memory
        self._logger = logger.bind(component="hypothesis_manager")

    async def propose(
        self,
        card_id: str,
        statement: str,
        success_criteria: list[dict[str, Any]] | None = None,
    ) -> Hypothesis:
        """새 가설을 제안한다. (P2 단계)

        Args:
            card_id: Research Card ID
            statement: 가설 진술
            success_criteria: 성공 기준 dict 리스트

        Returns:
            생성된 Hypothesis
        """
        hyp = Hypothesis(
            id=str(uuid.uuid4()),
            statement=statement,
            status=HypothesisStatus.PROPOSED,
            success_criteria=success_criteria or [],
        )

        if self._session_mem:
            hyp.card_id = card_id  # type: ignore[attr-defined]
            await self._session_mem.save_hypothesis(hyp)

        self._logger.info(
            "hypothesis_proposed",
            card_id=card_id,
            hyp_id=hyp.id,
            statement=statement[:50],
        )
        return hyp

    async def start_testing(self, hypothesis: Hypothesis) -> Hypothesis:
        """가설 테스팅을 시작한다. (D2 단계)

        Args:
            hypothesis: 대상 가설

        Returns:
            업데이트된 Hypothesis
        """
        hypothesis.status = HypothesisStatus.TESTING
        hypothesis.updated_at = datetime.now()

        if self._session_mem:
            await self._session_mem.update_hypothesis_status(
                hypothesis.id, hypothesis.status.value
            )

        self._logger.info("hypothesis_testing_started", hyp_id=hypothesis.id)
        return hypothesis

    async def add_evidence(
        self,
        hypothesis: Hypothesis,
        evidence: dict[str, Any],
        supports: bool,
    ) -> Hypothesis:
        """가설에 증거를 추가한다. (C1~C3 단계)

        Args:
            hypothesis: 대상 가설
            evidence: 증거 데이터 (예: {"source": "mace_md", "value": 148.5})
            supports: 지지 증거이면 True, 반대면 False

        Returns:
            업데이트된 Hypothesis
        """
        if supports:
            hypothesis.evidence_for.append(evidence)
        else:
            hypothesis.evidence_against.append(evidence)

        hypothesis.updated_at = datetime.now()

        self._logger.info(
            "evidence_added",
            hyp_id=hypothesis.id,
            supports=supports,
        )
        return hypothesis

    async def judge(self, hypothesis: Hypothesis) -> HypothesisStatus:
        """가설을 판정한다. (C2 단계)

        지지/반대 증거 비율과 성공 기준으로 자동 판정한다.

        Args:
            hypothesis: 대상 가설

        Returns:
            판정된 HypothesisStatus
        """
        n_for = len(hypothesis.evidence_for)
        n_against = len(hypothesis.evidence_against)

        if n_for == 0 and n_against == 0:
            return hypothesis.status

        if n_against == 0 and n_for > 0:
            hypothesis.status = HypothesisStatus.CONFIRMED
            hypothesis.confidence = 1.0
        elif n_for == 0 and n_against > 0:
            hypothesis.status = HypothesisStatus.REJECTED
            hypothesis.confidence = 0.0
        elif n_for > n_against:
            hypothesis.status = HypothesisStatus.PARTIAL
            hypothesis.confidence = n_for / (n_for + n_against)
        else:
            hypothesis.status = HypothesisStatus.REJECTED
            hypothesis.confidence = n_for / (n_for + n_against)

        hypothesis.updated_at = datetime.now()

        if self._session_mem:
            await self._session_mem.update_hypothesis_status(
                hypothesis.id, hypothesis.status.value
            )

        self._logger.info(
            "hypothesis_judged",
            hyp_id=hypothesis.id,
            status=hypothesis.status.value,
            confidence=hypothesis.confidence,
        )
        return hypothesis.status

    async def revise(
        self,
        hypothesis: Hypothesis,
        new_statement: str,
    ) -> Hypothesis:
        """가설을 수정한다. (A3 단계)

        기존 가설을 ARCHIVED로 변경하고 새 가설을 생성한다.

        Args:
            hypothesis: 기존 가설
            new_statement: 새 가설 진술

        Returns:
            새로 생성된 Hypothesis
        """
        hypothesis.status = HypothesisStatus.ARCHIVED
        hypothesis.updated_at = datetime.now()

        if self._session_mem:
            await self._session_mem.update_hypothesis_status(
                hypothesis.id, hypothesis.status.value
            )

        new_hyp = Hypothesis(
            id=str(uuid.uuid4()),
            statement=new_statement,
            status=HypothesisStatus.PROPOSED,
        )

        self._logger.info(
            "hypothesis_revised",
            old_id=hypothesis.id,
            new_id=new_hyp.id,
        )
        return new_hyp
