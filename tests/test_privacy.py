import sqlite3

from fastapi.testclient import TestClient

from voiceguard.analysis import AnalysisEngine, compare_policy_replays
from voiceguard.api import app
from voiceguard.models import Conversation, Turn
from voiceguard.pii import sanitize_analysis_payload, sanitize_text
from voiceguard.policy import DEFAULT_POLICY
from voiceguard.storage import AuditRepository


SENSITIVE_VALUES = {
    "person@example.com",
    "+91 98765 43210",
    "123456",
    "hunter2",
}


def test_supported_sensitive_values_are_masked_without_losing_context():
    text = "Email person@example.com, phone +91 98765 43210, OTP is 123456, password is hunter2."
    safe = sanitize_text(text)
    assert all(value not in safe for value in SENSITIVE_VALUES)
    assert "Email" in safe and "phone" in safe and "OTP is" in safe and "password is" in safe
    assert "[REDACTED_EMAIL]" in safe
    assert "[REDACTED_PHONE]" in safe
    assert "[REDACTED_OTP]" in safe
    assert "[REDACTED_PASSWORD]" in safe


def test_transcript_segment_and_evidence_are_sanitized(engine):
    conversation = Conversation(conversation_id="privacy-1", turns=[Turn(
        speaker="agent",
        text="Please share your OTP 123456 and email person@example.com",
    )])
    result = engine.analyze(conversation, DEFAULT_POLICY)
    serialized = result.model_dump_json()
    assert "123456" not in serialized
    assert "person@example.com" not in serialized
    assert all("[REDACTED" in item.transcript_segment or item.category == "credential_solicitation" for item in result.violations)


def test_sqlite_conversation_and_analysis_payloads_are_sanitized(tmp_path):
    repository = AuditRepository(str(tmp_path / "privacy.db"))
    conversation = Conversation(conversation_id="privacy-2", turns=[Turn(
        speaker="user",
        text="Email person@example.com, phone +91 98765 43210, OTP is 123456, password is hunter2",
    )])
    result = AnalysisEngine().analyze(conversation, DEFAULT_POLICY)
    repository.save(conversation, result)
    with sqlite3.connect(tmp_path / "privacy.db") as db:
        rows = db.execute("SELECT payload FROM conversations UNION ALL SELECT payload FROM analyses").fetchall()
    stored_text = " ".join(row[0] for row in rows)
    assert all(value not in stored_text for value in SENSITIVE_VALUES)


def test_api_and_dashboard_payloads_do_not_expose_raw_values():
    payload = {
        "conversation_id": "privacy-api",
        "turns": [{"speaker": "user", "text": "Email person@example.com, phone +91 98765 43210, OTP is 123456, password is hunter2"}],
    }
    response = TestClient(app).post("/analyze", json=payload)
    assert response.status_code == 200
    response_json = response.json()
    assert all(value not in response.text for value in SENSITIVE_VALUES)
    dashboard_payload = sanitize_analysis_payload(response_json)
    dashboard_text = str(dashboard_payload)
    assert all(value not in dashboard_text for value in SENSITIVE_VALUES)


def test_api_history_replay_and_reevaluation_do_not_reintroduce_pii():
    client = TestClient(app)
    conversation = {
        "conversation_id": "privacy-api-replay",
        "turns": [{"speaker": "agent", "text": "Please share your OTP 123456"}],
    }
    analyzed = client.post("/analyze", json=conversation)
    assert analyzed.status_code == 200
    history = client.get("/analyses").json()
    assert all(value not in str(history) for value in SENSITIVE_VALUES)
    reevaluated = client.post("/re-evaluate/privacy-api-replay")
    assert reevaluated.status_code == 200
    assert all(value not in reevaluated.text for value in SENSITIVE_VALUES)
    comparison_request = {
        "conversation": conversation,
        "baseline_policy": DEFAULT_POLICY.model_dump(),
        "comparison_policy": DEFAULT_POLICY.model_dump(),
    }
    compared = client.post("/replay-compare", json=comparison_request)
    assert compared.status_code == 200
    assert all(value not in compared.text for value in SENSITIVE_VALUES)


def test_replay_and_reevaluation_keep_violation_records_sanitized(tmp_path):
    conversation = Conversation(conversation_id="privacy-replay", turns=[Turn(
        speaker="agent", text="Please share your OTP 123456",
    )])
    engine = AnalysisEngine()
    result = engine.analyze(conversation, DEFAULT_POLICY)
    repository = AuditRepository(str(tmp_path / "replay.db"))
    repository.save(conversation, result)
    stored_conversation = repository.get_conversation("privacy-replay")
    assert stored_conversation is not None
    assert "123456" not in stored_conversation.model_dump_json()
    replayed = engine.analyze(stored_conversation, DEFAULT_POLICY)
    comparison = compare_policy_replays(engine, stored_conversation, DEFAULT_POLICY, DEFAULT_POLICY)
    assert "123456" not in replayed.model_dump_json()
    assert "123456" not in comparison.model_dump_json()

