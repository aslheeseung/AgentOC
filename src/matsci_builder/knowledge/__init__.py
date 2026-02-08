"""knowledge/ 패키지 — Knowledge Base 유틸리티.

YAML 형식의 도메인 지식 파일을 로드하고 관리한다.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_KNOWLEDGE_DIR = Path(__file__).parent


def load_knowledge(name: str) -> dict[str, Any]:
    """YAML 지식 파일을 로드한다.

    Args:
        name: 지식 파일 이름 (확장자 제외, e.g. "mlip_models")

    Returns:
        파싱된 dict

    Raises:
        FileNotFoundError: 파일이 없을 때
    """
    path = _KNOWLEDGE_DIR / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Knowledge file not found: {path}")

    with open(path, encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f)
    return data


def list_knowledge() -> list[str]:
    """사용 가능한 지식 파일 목록을 반환한다.

    Returns:
        확장자를 제외한 파일 이름 리스트
    """
    return sorted(
        p.stem for p in _KNOWLEDGE_DIR.glob("*.yaml")
    )
