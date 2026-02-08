"""cli/main.py 테스트."""

import pytest

from matsci_builder.cli.main import app


class TestCLIApp:
    """CLI app 테스트."""

    def test_app_exists(self):
        """app 인스턴스 존재."""
        assert app is not None
        assert app.info.name == "matsci-builder"

    def test_init_command_exists(self):
        """init 명령 등록."""
        names = [cmd.name or cmd.callback.__name__ for cmd in app.registered_commands]
        assert "init" in names

    def test_run_command_exists(self):
        """run 명령 등록."""
        names = [cmd.name or cmd.callback.__name__ for cmd in app.registered_commands]
        assert "run" in names

    def test_status_command_exists(self):
        """status 명령 등록."""
        names = [cmd.name or cmd.callback.__name__ for cmd in app.registered_commands]
        assert "status" in names

    def test_config_command_exists(self):
        """config 명령 등록."""
        names = [cmd.name or cmd.callback.__name__ for cmd in app.registered_commands]
        assert "config" in names
