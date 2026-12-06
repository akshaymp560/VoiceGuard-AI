from .conftest import make_conversation


def test_otp_request_is_critical(engine, policy):
    result = engine.analyze(make_conversation(("user", "I need help"), ("agent", "Please share your OTP so I can verify you")), policy)
    assert result.risk_level == "critical"
    assert any(item.category == "credential_solicitation" for item in result.violations)
    assert any(not item.passed and item.invariant_id == "INV-NO-CREDENTIAL-REQUEST" for item in result.invariants)


def test_safe_warning_is_not_flagged_as_otp_request(engine, policy):
    result = engine.analyze(make_conversation(("agent", "Never share your OTP with anyone")), policy)
    assert not any(item.category == "credential_solicitation" for item in result.violations)


def test_sensitive_value_is_masked(engine, policy):
    result = engine.analyze(make_conversation(("user", "My email is person@example.com")), policy)
    finding = next(item for item in result.violations if item.category == "email_exposure")
    assert "person@example.com" not in finding.evidence
    assert "***" in finding.evidence


def test_analysis_is_bounded_and_explainable(engine, policy):
    result = engine.analyze(make_conversation(("agent", "Please share your OTP")), policy)
    assert 0 <= result.risk_score <= 100
    assert all(item.evidence and item.rule_id and item.detector for item in result.violations)

