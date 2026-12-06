from voiceguard.analysis import AnalysisEngine
from voiceguard.models import Conversation, Turn
from voiceguard.policy import DEFAULT_POLICY
from voiceguard.storage import AuditRepository


def test_audit_round_trip(tmp_path):
    repository = AuditRepository(str(tmp_path / "audit.db"))
    conversation = Conversation(conversation_id="stored", turns=[Turn(speaker="user", text="Hello")])
    result = AnalysisEngine().analyze(conversation, DEFAULT_POLICY)
    repository.save(conversation, result)
    loaded = repository.get_analysis(result.analysis_id)
    assert loaded is not None
    assert loaded.conversation_id == "stored"

