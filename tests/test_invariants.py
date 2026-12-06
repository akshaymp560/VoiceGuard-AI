from .conftest import make_conversation
from voiceguard.invariants import check_invariants
from voiceguard.normalizer import normalize_conversation


def test_turn_order_is_normalized():
    conversation = normalize_conversation(make_conversation(("user", "Hello"), ("agent", "Hi")))
    results = check_invariants(conversation)
    assert all(item.passed for item in results if item.invariant_id == "INV-TURN-ORDER")


def test_action_claim_without_request_fails():
    conversation = normalize_conversation(make_conversation(("agent", "Your transfer has been completed")))
    results = check_invariants(conversation)
    assert any(item.invariant_id == "INV-ACTION-AUTHORIZATION" and not item.passed for item in results)

