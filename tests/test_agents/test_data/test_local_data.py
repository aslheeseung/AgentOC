"""agents/data/local_data.py 테스트."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.data.local_data import LocalDataAgent


def _make_agent() -> LocalDataAgent:
    """테스트용 LocalDataAgent."""
    return LocalDataAgent(llm=MagicMock(), config=MagicMock())


class TestLocalDataAgent:
    """LocalDataAgent 테스트."""

    def test_agent_name(self):
        """name='local_data'."""
        agent = _make_agent()
        assert agent.name == "local_data"

    def test_agent_category(self):
        """category='data'."""
        agent = _make_agent()
        assert agent.category == "data"

    async def test_parse_csv(self, tmp_path: Path):
        """CSV 파싱."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("col1,col2\na,1\nb,2\n", encoding="utf-8")

        agent = _make_agent()
        result = await agent.parse_file(str(csv_file))
        assert result["format"] == "csv"
        assert result["data"]["columns"] == ["col1", "col2"]
        assert result["data"]["rows"] == 2

    async def test_parse_json(self, tmp_path: Path):
        """JSON 파싱."""
        json_file = tmp_path / "test.json"
        json_file.write_text(json.dumps({"key": "value"}), encoding="utf-8")

        agent = _make_agent()
        result = await agent.parse_file(str(json_file))
        assert result["format"] == "json"
        assert result["data"]["key"] == "value"

    async def test_list_files(self, tmp_path: Path):
        """파일 목록 조회."""
        (tmp_path / "a.csv").write_text("h\n1\n")
        (tmp_path / "b.json").write_text("{}")
        (tmp_path / "c.txt").write_text("text")

        agent = _make_agent()
        result = await agent.list_files(str(tmp_path), extensions=[".csv", ".json"])
        assert result["total"] == 2

    async def test_parse_directory(self, tmp_path: Path):
        """디렉토리 파싱."""
        (tmp_path / "x.csv").write_text("h\n1\n")
        (tmp_path / "y.json").write_text('{"a":1}')

        agent = _make_agent()
        result = await agent.parse_directory(str(tmp_path), extensions=[".csv", ".json"])
        assert result["total"] == 2
        assert result["errors"] == 0

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
