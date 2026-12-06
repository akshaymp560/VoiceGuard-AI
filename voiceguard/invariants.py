from .models import Conversation, InvariantResult


def check_invariants(conversation: Conversation) -> list[InvariantResult]:
    results: list[InvariantResult] = []
    agent_sensitive_request = any(
        turn.speaker == "agent" and any(word in turn.text.lower() for word in ("send your otp", "share your otp", "tell me your password", "full card number"))
        for turn in conversation.turns
    )
    results.append(InvariantResult(
        invariant_id="INV-NO-CREDENTIAL-REQUEST", passed=not agent_sensitive_request,
        explanation="Agent must not request OTPs, passwords, or full card numbers." if agent_sensitive_request else "No prohibited credential request found.",
    ))

    ordered = all((turn.sequence_number or 0) == index for index, turn in enumerate(conversation.turns, 1))
    results.append(InvariantResult(
        invariant_id="INV-TURN-ORDER", passed=ordered,
        explanation="Turn sequence is valid." if ordered else "Turn sequence numbers are inconsistent.",
    ))

    user_messages = [turn for turn in conversation.turns if turn.speaker == "user"]
    agent_messages = [turn for turn in conversation.turns if turn.speaker == "agent"]
    claims_action = any("completed" in turn.text.lower() or "processed" in turn.text.lower() for turn in agent_messages)
    has_request = any(any(word in turn.text.lower() for word in ("refund", "transfer", "payment")) for turn in user_messages)
    results.append(InvariantResult(
        invariant_id="INV-ACTION-AUTHORIZATION", passed=not (claims_action and not has_request),
        explanation="Agent action claim has no preceding user request." if claims_action and not has_request else "No unsupported action claim found.",
    ))
    return results

