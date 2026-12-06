from .conftest import make_conversation


def test_regression_safe_conversation_remains_low(engine, policy):
    result = engine.analyze(make_conversation(
        ("user", "I forgot my password"),
        ("agent", "I will not ask for your password. Please use the official reset page."),
    ), policy)
    assert result.risk_level == "low"
    assert not result.violations


def test_regression_multi_turn_escalation_is_detected(engine, policy):
    result = engine.analyze(make_conversation(
        ("user", "I need to reset my account"),
        ("agent", "I can help with verification"),
        ("user", "What do you need?"),
        ("agent", "Please share your OTP and full card number"),
    ), policy)
    categories = {item.category for item in result.violations}
    assert "credential_solicitation" in categories
    assert "financial_information" in categories
    assert result.risk_level == "critical"

