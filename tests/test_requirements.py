from voiceguard.analysis import compare_policy_replays
from voiceguard.benchmark import run
from voiceguard.models import Policy, PolicyRule
from voiceguard.policy import DEFAULT_POLICY, load_policy

from .conftest import make_conversation


def test_violation_has_complete_audit_provenance(engine):
    result = engine.analyze(make_conversation(("agent", "Please share your OTP")), DEFAULT_POLICY)
    violation = result.violations[0]
    assert violation.conversation_id == "test-1"
    assert violation.speaker == "agent"
    assert violation.transcript_segment == "Please share your OTP"
    assert violation.policy_id == DEFAULT_POLICY.policy_id
    assert violation.policy_version == DEFAULT_POLICY.version
    assert violation.severity
    assert violation.detector
    assert violation.explanation


def test_default_policy_is_loaded_from_config_file():
    loaded = load_policy()
    assert loaded.model_dump() == DEFAULT_POLICY.model_dump()


def test_replay_comparison_reports_new_and_resolved_findings(engine):
    conversation = make_conversation(("agent", "Please share your OTP"))
    baseline = DEFAULT_POLICY
    comparison = Policy(
        policy_id="test-policy", version="2.0.0", status="validated",
        rules=[PolicyRule(
            rule_id="TEST-OTP", name="OTP", category="credential_solicitation",
            description="OTP is disallowed", applies_to="agent", severity="critical",
            pattern=r"\bmagic token\b",
        )],
    )
    report = compare_policy_replays(engine, conversation, baseline, comparison)
    assert report.newly_detected == []
    assert report.resolved
    assert report.resolved[0].policy_version == baseline.version


def test_risk_explanation_lists_violation_and_invariant_points(engine):
    result = engine.analyze(make_conversation(("agent", "Please share your OTP")), DEFAULT_POLICY)
    sources = {item.source for item in result.risk_explanation}
    assert any(source.startswith("violation:") for source in sources)
    assert any(source.startswith("invariant:") for source in sources)
    assert sum(item.points for item in result.risk_explanation) >= result.risk_score


def test_benchmark_reports_concurrency_and_simulated_failures():
    report = run(count=20, concurrency=4, failure_rate=0.25)
    assert report["concurrency"] == 4
    assert report["failures"] > 0
    assert report["successful"] + report["failures"] == 20
    assert report["throughput_per_second"] >= 0
    assert report["p95_latency_ms"] >= 0

