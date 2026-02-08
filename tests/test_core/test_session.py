"""core/session.py 테스트."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from matsci_builder.core.session import (
    SessionError,
    SessionManager,
    SessionNotStartedError,
    _HELP_TEXT,
)


def _mock_config():
    """테스트용 MatSciConfig mock."""
    config = MagicMock()
    config.project_name = "test-project"
    config.memory.working_max_size = 100
    config.memory.research_cards.db_path = ":memory:"
    config.memory.vector_store.persist_dir = "/tmp/test_vec"
    config.agents = MagicMock()
    config.agents.core = []
    config.agents.data = []
    config.agents.simulation = []
    config.agents.ml = []
    config.agents.analysis = []
    config.agents.experiment = []
    config.agents.output = []
    config.llm = MagicMock()
    return config


class TestSessionManagerInit:
    """SessionManager 초기화 테스트."""

    def test_init_default_path(self):
        """기본 config_path."""
        mgr = SessionManager()
        assert mgr.config_path == "matsci-builder.yaml"
        assert mgr.is_active is False
        assert mgr.turn_count == 0

    def test_init_custom_path(self):
        """커스텀 config_path."""
        mgr = SessionManager("custom.yaml")
        assert mgr.config_path == "custom.yaml"


class TestSessionManagerStartup:
    """SessionManager startup 테스트."""

    @patch("matsci_builder.core.session.LongTermMemory")
    @patch("matsci_builder.core.session.SessionMemory")
    @patch("matsci_builder.core.session.LLMProviderFactory")
    @patch("matsci_builder.core.session.ConfigLoader")
    async def test_startup_creates_components(
        self, mock_loader, mock_llm_factory, mock_session_mem, mock_ltm
    ):
        """startup 후 모든 컴포넌트가 생성된다."""
        mock_loader.load.return_value = _mock_config()
        mock_llm_factory.create.return_value = MagicMock()

        sm_instance = AsyncMock()
        sm_instance.init_db = AsyncMock()
        mock_session_mem.return_value = sm_instance

        ltm_instance = AsyncMock()
        ltm_instance.init = AsyncMock()
        mock_ltm.return_value = ltm_instance

        mgr = SessionManager("test.yaml")
        result = await mgr.startup()

        assert result is mgr
        assert mgr.config is not None
        assert mgr.llm is not None
        assert mgr.working is not None
        assert mgr.session_mem is not None
        assert mgr.longterm is not None
        assert mgr.card_manager is not None
        assert mgr.registry is not None

    @patch("matsci_builder.core.session.LongTermMemory")
    @patch("matsci_builder.core.session.SessionMemory")
    @patch("matsci_builder.core.session.LLMProviderFactory")
    @patch("matsci_builder.core.session.ConfigLoader")
    async def test_startup_is_active(
        self, mock_loader, mock_llm_factory, mock_session_mem, mock_ltm
    ):
        """startup 후 is_active=True."""
        mock_loader.load.return_value = _mock_config()
        mock_llm_factory.create.return_value = MagicMock()
        sm_instance = AsyncMock()
        sm_instance.init_db = AsyncMock()
        mock_session_mem.return_value = sm_instance
        ltm_instance = AsyncMock()
        ltm_instance.init = AsyncMock()
        mock_ltm.return_value = ltm_instance

        mgr = SessionManager()
        await mgr.startup()
        assert mgr.is_active is True
        assert mgr.start_time is not None


class TestSessionManagerShutdown:
    """SessionManager shutdown 테스트."""

    async def _create_started_mgr(self):
        """startup 완료된 mock SessionManager."""
        mgr = SessionManager()
        mgr.config = _mock_config()
        mgr.llm = MagicMock()
        mgr.working = AsyncMock()
        mgr.working.flush_to_session = AsyncMock(return_value=5)
        mgr.session_mem = AsyncMock()
        mgr.session_mem.save_card = AsyncMock()
        mgr.session_mem.save_session_summary = AsyncMock()
        mgr.session_mem.close = AsyncMock()
        mgr.longterm = AsyncMock()
        mgr.longterm.persist = AsyncMock()
        mgr.card_manager = AsyncMock()
        mgr.card_manager.get_active = AsyncMock(return_value=[])
        mgr.registry = MagicMock()
        mgr.is_active = True
        mgr.start_time = MagicMock()
        mgr.start_time.isoformat = MagicMock(return_value="2026-01-01T00:00:00")
        return mgr

    async def test_shutdown_flushes(self):
        """shutdown 시 flush 호출."""
        mgr = await self._create_started_mgr()
        with patch("matsci_builder.core.session.ConfigLoader"):
            await mgr.shutdown()
        mgr.working.flush_to_session.assert_called_once()

    async def test_shutdown_closes_db(self):
        """shutdown 시 DB close."""
        mgr = await self._create_started_mgr()
        with patch("matsci_builder.core.session.ConfigLoader"):
            await mgr.shutdown()
        mgr.session_mem.close.assert_called_once()

    async def test_shutdown_is_inactive(self):
        """shutdown 후 is_active=False."""
        mgr = await self._create_started_mgr()
        with patch("matsci_builder.core.session.ConfigLoader"):
            await mgr.shutdown()
        assert mgr.is_active is False

    async def test_shutdown_persists_longterm(self):
        """shutdown 시 LongTermMemory persist."""
        mgr = await self._create_started_mgr()
        with patch("matsci_builder.core.session.ConfigLoader"):
            await mgr.shutdown()
        mgr.longterm.persist.assert_called_once()


class TestHandleCommand:
    """handle_command 테스트."""

    async def test_handle_command_status(self):
        """'/status' 명령."""
        mgr = SessionManager()
        mgr.config = _mock_config()
        mgr.is_active = True
        mgr.turn_count = 3
        mgr.registry = MagicMock()
        mgr.registry.list_names.return_value = ["pm", "planner"]
        result = await mgr.handle_command("/status")
        assert "test-project" in result
        assert "3" in result

    async def test_handle_command_help(self):
        """'/help' 명령."""
        mgr = SessionManager()
        result = await mgr.handle_command("/help")
        assert result == _HELP_TEXT

    async def test_handle_command_unknown(self):
        """알 수 없는 명령."""
        mgr = SessionManager()
        result = await mgr.handle_command("/foo")
        assert "알 수 없는 명령어" in result
