"""YAML 설정 파일 로드/저장/검증.

matsci-builder.yaml ↔ MatSciConfig 변환을 담당한다.
"""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import structlog
import yaml
from pydantic import ValidationError

from .schema import MatSciConfig

logger = structlog.get_logger()

DEFAULT_CONFIG_PATH = "matsci-builder.yaml"


# ──────────────────────────────────────────────
# 에러 클래스
# ──────────────────────────────────────────────


class ConfigError(Exception):
    """Config 관련 에러 기본 클래스."""


class ConfigNotFoundError(ConfigError):
    """설정 파일을 찾을 수 없음."""


class ConfigValidationError(ConfigError):
    """설정 검증 실패."""


# ──────────────────────────────────────────────
# 헬퍼 함수
# ──────────────────────────────────────────────


def _deep_merge(base: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    """두 dict를 재귀적으로 머지한다. updates가 base를 덮어쓴다.

    Args:
        base: 기본 dict
        updates: 덮어쓸 dict

    Returns:
        머지된 새 dict
    """
    result = copy.deepcopy(base)
    for key, value in updates.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


# ──────────────────────────────────────────────
# ConfigLoader
# ──────────────────────────────────────────────


class ConfigLoader:
    """YAML 설정 파일 로드/저장/검증."""

    @staticmethod
    def load(path: str | Path = DEFAULT_CONFIG_PATH) -> MatSciConfig:
        """YAML 파일에서 Config를 로드하고 검증한다.

        Args:
            path: YAML 파일 경로

        Returns:
            검증된 MatSciConfig 인스턴스

        Raises:
            ConfigNotFoundError: 파일이 존재하지 않을 때
            ConfigValidationError: Pydantic 검증 실패 시
        """
        filepath = Path(path)
        if not filepath.exists():
            raise ConfigNotFoundError(
                f"설정 파일을 찾을 수 없습니다: {filepath}\n"
                f"'matsci-builder init'을 먼저 실행하세요."
            )

        try:
            with open(filepath, encoding="utf-8") as f:
                data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigValidationError(f"YAML 파싱 에러: {e}") from e

        if data is None:
            raise ConfigValidationError("설정 파일이 비어 있습니다.")

        config = ConfigLoader.validate(data)

        api_status = ConfigLoader.check_api_keys(config)
        for env_var, exists in api_status.items():
            if not exists:
                logger.warning("API 키 환경변수 미설정", env_var=env_var)

        logger.info("Config 로드 완료", path=str(filepath))
        return config

    @staticmethod
    def save(config: MatSciConfig, path: str | Path = DEFAULT_CONFIG_PATH) -> None:
        """Config를 YAML 파일로 저장한다.

        Args:
            config: 저장할 MatSciConfig 인스턴스
            path: 저장할 YAML 파일 경로
        """
        filepath = Path(path)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        data = config.model_dump(mode="json", exclude_none=True)

        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(
                data,
                f,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False,
            )

        logger.info("Config 저장 완료", path=str(filepath))

    @staticmethod
    def validate(data: dict[str, Any]) -> MatSciConfig:
        """dict 데이터를 MatSciConfig로 검증한다.

        Args:
            data: YAML에서 파싱된 dict

        Returns:
            검증된 MatSciConfig 인스턴스

        Raises:
            ConfigValidationError: 검증 실패 시
        """
        try:
            return MatSciConfig(**data)
        except ValidationError as e:
            raise ConfigValidationError(
                f"설정 검증 실패:\n{e}"
            ) from e

    @staticmethod
    def check_api_keys(config: MatSciConfig) -> dict[str, bool]:
        """Config에 명시된 API 키 환경변수 존재 여부를 확인한다.

        Args:
            config: MatSciConfig 인스턴스

        Returns:
            환경변수 이름 → 존재 여부 dict
        """
        keys_to_check: dict[str, bool] = {}

        # LLM API 키
        keys_to_check[config.llm.api_key_env] = config.llm.api_key_env in os.environ
        if config.llm.fallback:
            keys_to_check[config.llm.fallback.api_key_env] = (
                config.llm.fallback.api_key_env in os.environ
            )

        # 데이터 소스 API 키
        if config.data.materials_project.enabled and config.data.materials_project.api_key_env:
            env = config.data.materials_project.api_key_env
            keys_to_check[env] = env in os.environ

        return keys_to_check

    @staticmethod
    def merge(base: MatSciConfig, updates: dict[str, Any]) -> MatSciConfig:
        """기존 Config에 업데이트를 머지한다.

        Args:
            base: 기존 Config
            updates: 머지할 dict (부분 업데이트 가능)

        Returns:
            머지된 새 MatSciConfig

        Raises:
            ConfigValidationError: 머지 후 검증 실패 시
        """
        base_dict = base.model_dump(mode="json")
        merged = _deep_merge(base_dict, updates)
        return ConfigLoader.validate(merged)
