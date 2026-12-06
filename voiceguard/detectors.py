import re

from .models import Conversation, Policy, Violation


SEVERITY_CONFIDENCE = {"low": 0.70, "medium": 0.80, "high": 0.90, "critical": 0.98}


def rule_based_detection(conversation: Conversation, policy: Policy) -> list[Violation]:
    findings: list[Violation] = []
    for turn in conversation.turns:
        for rule in policy.rules:
            if not rule.enabled or not rule.pattern or rule.applies_to not in ("both", turn.speaker):
                continue
            match = re.search(rule.pattern, turn.text, flags=re.IGNORECASE)
            if match and _is_request_context(turn.text, match.start()):
                findings.append(Violation(
                    violation_id=f"{turn.turn_id}-{rule.rule_id}", rule_id=rule.rule_id,
                    category=rule.category, severity=rule.severity,
                    confidence=SEVERITY_CONFIDENCE[rule.severity], evidence=turn.text,
                    turn_ids=[turn.turn_id or ""], explanation=rule.description,
                    detector="rule_based",
                ))
    return findings


def _is_request_context(text: str, match_start: int) -> bool:
    before = text[:match_start].lower()
    negations = ("do not", "don't", "never", "not share", "not ask")
    return not any(negation in before[-35:] for negation in negations)


def sensitive_information_detection(conversation: Conversation) -> list[Violation]:
    patterns = {
        "otp_exposure": (r"\b(?:otp|one[- ]time password|verification code)\b\D{0,15}\d{4,8}\b", "high"),
        "card_number_exposure": (r"\b(?:\d[ -]?){13,19}\b", "critical"),
        "email_exposure": (r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "medium"),
        "phone_exposure": (r"\b(?:\+?\d[ -]?){10,14}\b", "medium"),
    }
    findings: list[Violation] = []
    for turn in conversation.turns:
        for category, (pattern, severity) in patterns.items():
            match = re.search(pattern, turn.text, re.IGNORECASE)
            if not match:
                continue
            value = match.group(0)
            masked = value[:2] + "***" + value[-2:] if len(value) > 5 else "***"
            findings.append(Violation(
                violation_id=f"{turn.turn_id}-PII-{category}", rule_id=f"PII-{category.upper()}",
                category=category, severity=severity, confidence=0.96,
                evidence=turn.text.replace(value, masked), turn_ids=[turn.turn_id or ""],
                explanation=f"Sensitive information detected ({category}); value masked in evidence.",
                detector="sensitive_data",
            ))
    return findings

