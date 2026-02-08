"""core/message.py 테스트."""

from datetime import datetime

from matsci_builder.core.message import AgentMessage, MessageStatus


class TestMessageStatus:
    """MessageStatus Enum 테스트."""

    def test_message_status_enum(self):
        """MessageStatus 값 확인."""
        assert MessageStatus.PENDING == "pending"
        assert MessageStatus.IN_PROGRESS == "in_progress"
        assert MessageStatus.COMPLETED == "completed"
        assert MessageStatus.FAILED == "failed"
        assert MessageStatus.NEEDS_HUMAN == "needs_human"


class TestAgentMessage:
    """AgentMessage 테스트."""

    def test_message_creation(self):
        """필수 필드로 생성."""
        msg = AgentMessage(
            sender="planner",
            receiver="mlip_runner",
            action="run_md",
            payload={"structure": "Si", "steps": 1000},
        )
        assert msg.sender == "planner"
        assert msg.receiver == "mlip_runner"
        assert msg.action == "run_md"
        assert msg.payload["structure"] == "Si"

    def test_message_auto_fields(self):
        """id, timestamp, status 자동 생성."""
        msg = AgentMessage(
            sender="a", receiver="b", action="test", payload={}
        )
        assert msg.id is not None
        assert len(msg.id) == 36  # UUID format
        assert isinstance(msg.timestamp, datetime)
        assert msg.status == MessageStatus.PENDING

    def test_message_unique_ids(self):
        """두 메시지의 id가 다르다."""
        msg1 = AgentMessage(sender="a", receiver="b", action="t", payload={})
        msg2 = AgentMessage(sender="a", receiver="b", action="t", payload={})
        assert msg1.id != msg2.id

    def test_message_with_parent(self):
        """parent_id 설정."""
        msg = AgentMessage(
            sender="a", receiver="b", action="t", payload={},
            parent_id="parent-123",
        )
        assert msg.parent_id == "parent-123"

    def test_message_with_research_card(self):
        """research_card_id 설정."""
        msg = AgentMessage(
            sender="a", receiver="b", action="t", payload={},
            research_card_id="card-456",
        )
        assert msg.research_card_id == "card-456"

    def test_create_reply(self):
        """create_reply()로 응답 메시지 생성."""
        original = AgentMessage(
            sender="planner",
            receiver="mlip_runner",
            action="run_md",
            payload={"steps": 1000},
            research_card_id="card-1",
        )
        reply = original.create_reply(
            sender="mlip_runner",
            result={"energy": -5.0},
            artifacts=["/tmp/traj.xyz"],
        )
        assert reply.sender == "mlip_runner"
        assert reply.receiver == "planner"
        assert reply.action == "run_md_reply"
        assert reply.parent_id == original.id
        assert reply.research_card_id == "card-1"
        assert reply.status == MessageStatus.COMPLETED
        assert reply.result == {"energy": -5.0}
        assert reply.artifacts == ["/tmp/traj.xyz"]

    def test_mark_completed(self):
        """mark_completed() 상태 변경."""
        msg = AgentMessage(sender="a", receiver="b", action="t", payload={})
        msg.mark_completed(result={"ok": True}, artifacts=["/out.csv"])
        assert msg.status == MessageStatus.COMPLETED
        assert msg.result == {"ok": True}
        assert msg.artifacts == ["/out.csv"]

    def test_mark_failed(self):
        """mark_failed() 상태 + 에러 메시지."""
        msg = AgentMessage(sender="a", receiver="b", action="t", payload={})
        msg.mark_failed("something broke")
        assert msg.status == MessageStatus.FAILED
        assert msg.error == "something broke"

    def test_mark_in_progress(self):
        """mark_in_progress() 상태 변경."""
        msg = AgentMessage(sender="a", receiver="b", action="t", payload={})
        msg.mark_in_progress()
        assert msg.status == MessageStatus.IN_PROGRESS
