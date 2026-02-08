"""세션 라이프사이클 관리.

세션 시작 시 Config → LLM → Memory → Agents를 초기화하고,
종료 시 상태를 안전하게 저장한다.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

from matsci_builder.config.loader import ConfigLoader
from matsci_builder.config.schema import MatSciConfig
from matsci_builder.core.llm_provider import BaseLLMProvider, LLMProviderFactory
from matsci_builder.core.registry import AgentRegistry
from matsci_builder.memory.longterm import LongTermMemory
from matsci_builder.memory.research_card import ResearchCardManager, SessionSummary
from matsci_builder.memory.session_mem import SessionMemory
from matsci_builder.memory.working import WorkingMemory

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# Errors
# ──────────────────────────────────────────────


class SessionError(Exception):
    """세션 에러 기본 클래스."""


class SessionNotStartedError(SessionError):
    """세션이 시작되지 않은 상태에서 호출."""


# ──────────────────────────────────────────────
# Commands
# ──────────────────────────────────────────────

_HELP_TEXT = """사용 가능한 명령어:
  /status  - 현재 세션 상태
  /cards   - 활성 Research Card 목록
  /help    - 이 도움말 표시
  /exit    - 세션 종료"""


# ──────────────────────────────────────────────
# SessionManager
# ──────────────────────────────────────────────


class SessionManager:
    """세션 라이프사이클 관리.

    startup()으로 시작하고 shutdown()으로 종료한다.
    async with 문으로도 사용 가능하다.
    """

    def __init__(self, config_path: str = "matsci-builder.yaml") -> None:
        """SessionManager를 초기화한다.

        Args:
            config_path: 설정 파일 경로
        """
        self.config_path = config_path
        self.config: MatSciConfig | None = None
        self.llm: BaseLLMProvider | None = None
        self.working: WorkingMemory | None = None
        self.session_mem: SessionMemory | None = None
        self.longterm: LongTermMemory | None = None
        self.card_manager: ResearchCardManager | None = None
        self.registry: AgentRegistry | None = None
        self.is_active: bool = False
        self.start_time: datetime | None = None
        self.turn_count: int = 0
        self._logger = logger.bind(component="session_manager")

    async def startup(self) -> SessionManager:
        """세션을 시작한다.

        Config 로드 → LLM 생성 → Memory 초기화 → Agents 빌드 → Card 복원.

        Returns:
            self (체이닝용)
        """
        self._logger.info("session_startup_begin", config_path=self.config_path)

        # 1. Config 로드
        self.config = ConfigLoader.load(self.config_path)

        # 2. LLM Provider 생성
        self.llm = LLMProviderFactory.create(self.config.llm)

        # 3. Memory 초기화
        self.working = WorkingMemory(max_size=self.config.memory.working_max_size)

        self.session_mem = SessionMemory(
            db_path=self.config.memory.research_cards.db_path
        )
        await self.session_mem.init_db()

        self.longterm = LongTermMemory(
            persist_dir=self.config.memory.vector_store.persist_dir
        )
        await self.longterm.init()

        # 4. ResearchCardManager
        self.card_manager = ResearchCardManager(session_memory=self.session_mem)

        # 5. Agent Registry 빌드
        self.registry = AgentRegistry(self.config)
        self.registry.build_all(llm=self.llm, memory=self.working)

        # 6. 활성 Research Card 확인
        active_cards = await self.card_manager.get_active()
        if active_cards:
            self._logger.info(
                "active_cards_restored",
                count=len(active_cards),
                card_ids=[c.id for c in active_cards],
            )

        # 7. 세션 상태
        self.is_active = True
        self.start_time = datetime.now()
        self.turn_count = 0

        self._logger.info(
            "session_startup_complete",
            agents=self.registry.list_names(),
            active_cards=len(active_cards),
        )
        return self

    async def shutdown(self) -> None:
        """세션을 종료한다.

        Flush → Card 저장 → 세션 요약 → Config 저장 → Persist → Close.
        """
        self._logger.info("session_shutdown_begin")
        self.is_active = False

        # 1. Working Memory → Session Memory flush
        if self.working and self.session_mem:
            flushed = await self.working.flush_to_session(self.session_mem)
            self._logger.info("memory_flushed", count=flushed)

        # 2. 활성 Research Card 저장
        if self.card_manager:
            active_cards = await self.card_manager.get_active()
            for card in active_cards:
                card.updated_at = datetime.now()
                await self.session_mem.save_card(card)

        # 3. 세션 요약 저장
        if self.session_mem and self.start_time:
            summary = SessionSummary(
                id=str(uuid.uuid4()),
                session_start=self.start_time,
                session_end=datetime.now(),
                summary=f"세션 {self.turn_count}턴 실행",
                active_card_ids=[
                    c.id for c in (await self.card_manager.get_active())
                ]
                if self.card_manager
                else [],
            )
            await self.session_mem.save_session_summary(summary)

        # 4. Config 저장
        if self.config:
            ConfigLoader.save(self.config, self.config_path)

        # 5. LongTermMemory persist
        if self.longterm:
            await self.longterm.persist()

        # 6. DB close
        if self.session_mem:
            await self.session_mem.close()

        self._logger.info("session_shutdown_complete", turns=self.turn_count)

    async def handle_command(self, command: str) -> str:
        """내장 명령어를 처리한다.

        Args:
            command: 명령어 문자열 (예: "/status", "/cards")

        Returns:
            명령 결과 문자열
        """
        cmd = command.strip().lower()

        if cmd == "/status":
            status = self.get_status()
            lines = [
                f"프로젝트: {status['project_name']}",
                f"세션 시작: {status['start_time']}",
                f"턴 수: {status['turn_count']}",
                f"활성: {status['is_active']}",
                f"등록 Agent: {', '.join(status['agents'])}",
            ]
            return "\n".join(lines)

        if cmd == "/cards":
            if not self.card_manager:
                return "세션이 시작되지 않았습니다."
            cards = await self.card_manager.get_active()
            if not cards:
                return "활성 Research Card가 없습니다."
            lines = []
            for c in cards:
                lines.append(
                    f"- [{c.id[:8]}] {c.title} ({c.current_phase}/{c.current_sub_phase})"
                )
            return "\n".join(lines)

        if cmd == "/help":
            return _HELP_TEXT

        return f"알 수 없는 명령어: {command}"

    def get_status(self) -> dict[str, Any]:
        """현재 세션 상태를 반환한다.

        Returns:
            세션 상태 dict
        """
        return {
            "project_name": self.config.project_name if self.config else "",
            "is_active": self.is_active,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "turn_count": self.turn_count,
            "agents": self.registry.list_names() if self.registry else [],
        }

    async def __aenter__(self) -> SessionManager:
        """async with 진입."""
        return await self.startup()

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """async with 탈출."""
        await self.shutdown()
