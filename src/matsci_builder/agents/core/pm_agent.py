"""Research PM Agent — PDCA 사이클을 조율하는 프로젝트 매니저.

연구 질문 해석, Research Card 관리, PDCA 상태 전이를 총괄한다.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import structlog

from matsci_builder.config.schema import MatSciConfig
from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import BaseLLMProvider
from matsci_builder.memory.research_card import ResearchCard
from matsci_builder.pdca.cycle import PDCACycleEngine
from matsci_builder.pdca.decision import DecisionEngine
from matsci_builder.pdca.hypothesis import HypothesisManager

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# Intent
# ──────────────────────────────────────────────


@dataclass
class Intent:
    """사용자 입력 해석 결과.

    Attributes:
        type: "new_research", "continue_research", "query", "command"
        question: 새 연구 질문 (new_research)
        card_id: Research Card ID (continue_research)
        query: 일반 질문 (query)
        command: 명령어 (command)
    """

    type: str
    question: str | None = None
    card_id: str | None = None
    query: str | None = None
    command: str | None = None


# ──────────────────────────────────────────────
# ResearchPMAgent
# ──────────────────────────────────────────────


class ResearchPMAgent(BaseAgent):
    """연구 PDCA 사이클을 조율하는 프로젝트 매니저 Agent.

    PDCACycleEngine, HypothesisManager, DecisionEngine을 통합하여
    연구의 전체 흐름을 관리한다.
    """

    name: str = "pm"
    description: str = "연구 PDCA 사이클을 조율하는 프로젝트 매니저"
    category: str = "core"

    def __init__(
        self,
        llm: BaseLLMProvider,
        config: MatSciConfig,
        **kwargs: Any,
    ) -> None:
        """ResearchPMAgent를 초기화한다.

        Args:
            llm: LLM Provider
            config: 전체 설정
            **kwargs: 추가 인자
        """
        super().__init__(llm=llm, config=config, **kwargs)

        self.pdca_engine = PDCACycleEngine(config.pdca)
        self.hypothesis_mgr = HypothesisManager()
        self.decision_engine = DecisionEngine(config.pdca)
        self.active_cards: dict[str, ResearchCard] = {}

    def _register_tools(self) -> None:
        """PM 도구를 등록한다."""

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "interpret", "new_question", "advance_phase"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "interpret":
            intent = await self.interpret(payload.get("user_input", ""))
            return {
                "type": intent.type,
                "question": intent.question,
                "card_id": intent.card_id,
                "query": intent.query,
                "command": intent.command,
            }

        if action == "new_question":
            return await self.handle_new_question(payload.get("question", ""))

        if action == "advance_phase":
            return await self.advance_phase(payload.get("card_id", ""))

        return {"error": f"Unknown action: {action}"}

    async def interpret(self, user_input: str) -> Intent:
        """사용자 입력을 해석하여 Intent를 반환한다.

        Args:
            user_input: 사용자 입력 문자열

        Returns:
            Intent
        """
        stripped = user_input.strip()

        # 명령어
        if stripped.startswith("/"):
            return Intent(type="command", command=stripped)

        # 활성 카드가 있으면 이어가기
        if self.active_cards:
            first_card_id = next(iter(self.active_cards))
            return Intent(type="continue_research", card_id=first_card_id)

        # 새 연구 질문
        return Intent(type="new_research", question=stripped)

    async def handle_new_question(self, question: str) -> dict[str, Any]:
        """새 연구 질문을 처리한다.

        Research Card를 생성하고 P1 단계를 시작한다.

        Args:
            question: 연구 질문

        Returns:
            생성된 Card 정보 dict
        """
        card = ResearchCard(
            id=str(uuid.uuid4()),
            title=question[:100],
            main_question=question,
            status="active",
            current_phase="plan",
            current_sub_phase="P1",
            cycle_number=1,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

        self.active_cards[card.id] = card

        self._logger.info(
            "new_research_card",
            card_id=card.id,
            question=question[:50],
        )

        return {
            "card_id": card.id,
            "title": card.title,
            "phase": card.current_phase,
            "sub_phase": card.current_sub_phase,
            "message": f"새 연구가 시작되었습니다: {card.title}",
        }

    async def advance_phase(self, card_id: str) -> dict[str, Any]:
        """PDCA 서브페이즈를 전진한다.

        Args:
            card_id: Research Card ID

        Returns:
            전진 결과 dict
        """
        card = self.active_cards.get(card_id)
        if not card:
            return {"error": f"Card not found: {card_id}"}

        prev_sub = card.current_sub_phase
        next_sub = self.pdca_engine.advance(card)

        needs_human = self.pdca_engine.needs_human(next_sub)

        self._logger.info(
            "phase_advanced",
            card_id=card_id,
            from_sub=prev_sub,
            to_sub=next_sub,
            needs_human=needs_human,
        )

        return {
            "card_id": card_id,
            "previous": prev_sub,
            "current": next_sub,
            "phase": card.current_phase,
            "needs_human": needs_human,
            "cycle": card.cycle_number,
        }

    def restore_cards(self, cards: list[ResearchCard]) -> None:
        """이전 세션의 Research Card를 복원한다.

        Args:
            cards: 복원할 Card 리스트
        """
        for card in cards:
            self.active_cards[card.id] = card
        self._logger.info("cards_restored", count=len(cards))

    def get_active_cards(self) -> list[ResearchCard]:
        """활성 Research Card 목록을 반환한다.

        Returns:
            활성 Card 리스트
        """
        return list(self.active_cards.values())
