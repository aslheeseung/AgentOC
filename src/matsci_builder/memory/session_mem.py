"""Session Memory — SQLite 기반 세션 간 영구 저장소.

Research Card, 가설, PDCA 사이클 이력, 세션 요약을 관리한다.
aiosqlite를 통해 비동기 SQLite 접근을 제공한다.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite
import structlog

from matsci_builder.memory.research_card import (
    Hypothesis,
    HypothesisStatus,
    ResearchCard,
    SessionSummary,
)
from matsci_builder.memory.store import MemoryStore

logger = structlog.get_logger()

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS research_cards (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    main_question TEXT,
    status TEXT DEFAULT 'active',
    current_phase TEXT,
    current_sub_phase TEXT,
    cycle_number INTEGER DEFAULT 1,
    data JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hypotheses (
    id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES research_cards(id) ON DELETE CASCADE,
    statement TEXT NOT NULL,
    status TEXT DEFAULT 'proposed',
    evidence_for JSON DEFAULT '[]',
    evidence_against JSON DEFAULT '[]',
    success_criteria JSON DEFAULT '[]',
    confidence REAL DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pdca_cycles (
    id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES research_cards(id) ON DELETE CASCADE,
    cycle_number INTEGER NOT NULL,
    phase_data JSON,
    compute_cost REAL DEFAULT 0.0,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS session_summaries (
    id TEXT PRIMARY KEY,
    session_start TIMESTAMP NOT NULL,
    session_end TIMESTAMP,
    summary TEXT,
    active_card_ids JSON DEFAULT '[]',
    key_decisions JSON DEFAULT '[]',
    next_steps JSON DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS kv_store (
    key TEXT PRIMARY KEY,
    value JSON,
    metadata JSON DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cards_status ON research_cards(status);
CREATE INDEX IF NOT EXISTS idx_hypotheses_card ON hypotheses(card_id);
CREATE INDEX IF NOT EXISTS idx_hypotheses_status ON hypotheses(status);
CREATE INDEX IF NOT EXISTS idx_cycles_card ON pdca_cycles(card_id);
CREATE INDEX IF NOT EXISTS idx_sessions_time ON session_summaries(session_start);
"""


class SessionMemory(MemoryStore):
    """SQLite 기반 Session Memory.

    aiosqlite를 사용하여 비동기 SQLite 접근을 제공한다.
    """

    def __init__(self, db_path: str) -> None:
        """SessionMemory를 초기화한다.

        Args:
            db_path: SQLite 데이터베이스 경로
        """
        self.db_path = db_path
        self._db: aiosqlite.Connection | None = None
        self._logger = logger.bind(component="session_memory")

    async def init_db(self) -> None:
        """데이터베이스를 초기화한다. 테이블이 없으면 생성한다."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self.db_path)
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(_SCHEMA_SQL)
        await self._db.commit()
        self._logger.info("db_initialized", path=self.db_path)

    async def close(self) -> None:
        """데이터베이스 연결을 닫는다."""
        if self._db:
            await self._db.close()
            self._db = None

    # ──────────────────────────────────────────
    # MemoryStore interface
    # ──────────────────────────────────────────

    async def store(self, key: str, value: Any, metadata: dict[str, Any] | None = None) -> None:
        """키-값 쌍을 저장한다."""
        assert self._db is not None
        await self._db.execute(
            "INSERT OR REPLACE INTO kv_store (key, value, metadata) VALUES (?, ?, ?)",
            (key, json.dumps(value), json.dumps(metadata or {})),
        )
        await self._db.commit()

    async def retrieve(self, key: str) -> Any:
        """키로 값을 조회한다."""
        assert self._db is not None
        async with self._db.execute(
            "SELECT value FROM kv_store WHERE key = ?", (key,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return json.loads(row[0])
        return None

    async def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """키워드 기반 검색."""
        assert self._db is not None
        results: list[dict[str, Any]] = []
        async with self._db.execute(
            "SELECT key, value, metadata FROM kv_store WHERE key LIKE ? LIMIT ?",
            (f"%{query}%", top_k),
        ) as cursor:
            async for row in cursor:
                results.append({
                    "key": row[0],
                    "value": json.loads(row[1]),
                    "metadata": json.loads(row[2]),
                })
        return results

    async def delete(self, key: str) -> bool:
        """키를 삭제한다."""
        assert self._db is not None
        cursor = await self._db.execute("DELETE FROM kv_store WHERE key = ?", (key,))
        await self._db.commit()
        return cursor.rowcount > 0

    async def list_keys(self, prefix: str | None = None) -> list[str]:
        """키 목록을 반환한다."""
        assert self._db is not None
        if prefix:
            sql = "SELECT key FROM kv_store WHERE key LIKE ?"
            params = (f"{prefix}%",)
        else:
            sql = "SELECT key FROM kv_store"
            params = ()
        keys: list[str] = []
        async with self._db.execute(sql, params) as cursor:
            async for row in cursor:
                keys.append(row[0])
        return keys

    # ──────────────────────────────────────────
    # Research Card
    # ──────────────────────────────────────────

    async def save_card(self, card: ResearchCard) -> None:
        """Research Card를 저장한다."""
        assert self._db is not None
        await self._db.execute(
            """INSERT OR REPLACE INTO research_cards
               (id, title, main_question, status, current_phase,
                current_sub_phase, cycle_number, data, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                card.id, card.title, card.main_question, card.status,
                card.current_phase, card.current_sub_phase, card.cycle_number,
                json.dumps({"tags": card.tags, "lessons": card.lessons_learned}),
                card.created_at.isoformat(), card.updated_at.isoformat(),
            ),
        )
        await self._db.commit()

    async def get_card(self, card_id: str) -> ResearchCard | None:
        """Research Card를 조회한다."""
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM research_cards WHERE id = ?", (card_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            return self._row_to_card(row)

    async def get_active_cards(self) -> list[ResearchCard]:
        """활성 Research Card 목록을 반환한다."""
        assert self._db is not None
        cards: list[ResearchCard] = []
        async with self._db.execute(
            "SELECT * FROM research_cards WHERE status = 'active'"
        ) as cursor:
            async for row in cursor:
                cards.append(self._row_to_card(row))
        return cards

    async def update_card_phase(self, card_id: str, phase: str, sub_phase: str) -> None:
        """Research Card의 phase를 업데이트한다."""
        assert self._db is not None
        await self._db.execute(
            """UPDATE research_cards
               SET current_phase = ?, current_sub_phase = ?, updated_at = ?
               WHERE id = ?""",
            (phase, sub_phase, datetime.now().isoformat(), card_id),
        )
        await self._db.commit()

    # ──────────────────────────────────────────
    # Hypothesis
    # ──────────────────────────────────────────

    async def save_hypothesis(self, hypothesis: Hypothesis) -> None:
        """Hypothesis를 저장한다."""
        assert self._db is not None
        await self._db.execute(
            """INSERT OR REPLACE INTO hypotheses
               (id, card_id, statement, status, evidence_for, evidence_against,
                success_criteria, confidence, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                hypothesis.id, getattr(hypothesis, "card_id", ""),
                hypothesis.statement, hypothesis.status.value,
                json.dumps(hypothesis.evidence_for),
                json.dumps(hypothesis.evidence_against),
                json.dumps(hypothesis.success_criteria),
                hypothesis.confidence,
                hypothesis.created_at.isoformat(),
                hypothesis.updated_at.isoformat(),
            ),
        )
        await self._db.commit()

    async def get_hypotheses(self, card_id: str) -> list[Hypothesis]:
        """Research Card의 가설 목록을 반환한다."""
        assert self._db is not None
        hypotheses: list[Hypothesis] = []
        async with self._db.execute(
            "SELECT * FROM hypotheses WHERE card_id = ?", (card_id,)
        ) as cursor:
            async for row in cursor:
                hypotheses.append(Hypothesis(
                    id=row[0],
                    statement=row[2],
                    status=HypothesisStatus(row[3]),
                    evidence_for=json.loads(row[4]),
                    evidence_against=json.loads(row[5]),
                    success_criteria=json.loads(row[6]),
                    confidence=row[7],
                    created_at=datetime.fromisoformat(row[8]),
                    updated_at=datetime.fromisoformat(row[9]),
                ))
        return hypotheses

    async def update_hypothesis_status(self, hyp_id: str, status: str) -> None:
        """Hypothesis의 상태를 업데이트한다."""
        assert self._db is not None
        await self._db.execute(
            "UPDATE hypotheses SET status = ?, updated_at = ? WHERE id = ?",
            (status, datetime.now().isoformat(), hyp_id),
        )
        await self._db.commit()

    # ──────────────────────────────────────────
    # Session Summary
    # ──────────────────────────────────────────

    async def save_session_summary(self, summary: SessionSummary) -> None:
        """세션 요약을 저장한다."""
        assert self._db is not None
        await self._db.execute(
            """INSERT OR REPLACE INTO session_summaries
               (id, session_start, session_end, summary,
                active_card_ids, key_decisions, next_steps)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                summary.id,
                summary.session_start.isoformat(),
                summary.session_end.isoformat() if summary.session_end else None,
                summary.summary,
                json.dumps(summary.active_card_ids),
                json.dumps(summary.key_decisions),
                json.dumps(summary.next_steps),
            ),
        )
        await self._db.commit()

    async def get_last_session(self) -> SessionSummary | None:
        """마지막 세션 요약을 반환한다."""
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM session_summaries ORDER BY session_start DESC LIMIT 1"
        ) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            return SessionSummary(
                id=row[0],
                session_start=datetime.fromisoformat(row[1]),
                session_end=datetime.fromisoformat(row[2]) if row[2] else None,
                summary=row[3] or "",
                active_card_ids=json.loads(row[4]) if row[4] else [],
                key_decisions=json.loads(row[5]) if row[5] else [],
                next_steps=json.loads(row[6]) if row[6] else [],
            )

    # ──────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────

    @staticmethod
    def _row_to_card(row: Any) -> ResearchCard:
        """DB row를 ResearchCard로 변환한다."""
        data = json.loads(row[7]) if row[7] else {}
        return ResearchCard(
            id=row[0],
            title=row[1],
            main_question=row[2] or "",
            status=row[3] or "active",
            current_phase=row[4] or "plan",
            current_sub_phase=row[5] or "P1",
            cycle_number=row[6] or 1,
            tags=data.get("tags", []),
            lessons_learned=data.get("lessons", []),
            created_at=datetime.fromisoformat(row[8]) if row[8] else datetime.now(),
            updated_at=datetime.fromisoformat(row[9]) if row[9] else datetime.now(),
        )
