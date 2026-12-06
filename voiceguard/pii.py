"""Centralized sanitization for transcript data crossing a trust boundary."""

import re
from typing import Any

from .models import AnalysisResult, Conversation, Violation


# These patterns cover the sensitive types implemented by VoiceGuard's
# detector. Labels are intentionally preserved so an auditor can understand
# the sentence without seeing the secret value.
EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
OTP_VALUE_PATTERN = re.compile(
    r"(?P<label>\b(?:otp|one[- ]time password|verification code)\b)"
    r"(?P<separator>\s*(?:is|:|=|of|was)?\s*)"
    r"(?P<value>\d{4,8})\b",
    re.IGNORECASE,
)
PASSWORD_VALUE_PATTERN = re.compile(
    r"(?P<label>\b(?:password|passcode|passwd)\b)"
    r"(?P<separator>\s*(?:is|:|=)\s+)"
    r"(?P<value>[^\s,.;!?]+)",
    re.IGNORECASE,
)
# A card-like sequence is checked before the broader phone pattern.
CARD_PATTERN = re.compile(r"(?<!\w)(?:\d[ -]?){12,18}\d(?!\w)")
PHONE_PATTERN = re.compile(r"(?<!\w)\+?\d[\d\s().-]{8,}\d(?!\w)")


def sanitize_text(text: str) -> str:
    """Mask supported secrets while preserving surrounding sentence context."""
    sanitized = OTP_VALUE_PATTERN.sub(
        lambda match: f"{match.group('label')}{match.group('separator')}[REDACTED_OTP]",
        text,
    )
    sanitized = PASSWORD_VALUE_PATTERN.sub(
        lambda match: f"{match.group('label')}{match.group('separator')}[REDACTED_PASSWORD]",
        sanitized,
    )
    sanitized = CARD_PATTERN.sub("[REDACTED_CARD]", sanitized)
    sanitized = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", sanitized)
    sanitized = PHONE_PATTERN.sub("[REDACTED_PHONE]", sanitized)
    return sanitized


def sanitize_value(value: Any) -> Any:
    """Recursively sanitize free-form values such as conversation metadata."""
    if isinstance(value, str):
        return sanitize_text(value)
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize_value(item) for key, item in value.items()}
    return value


def sanitize_conversation(conversation: Conversation) -> Conversation:
    turns = [turn.model_copy(update={"text": sanitize_text(turn.text)}) for turn in conversation.turns]
    return conversation.model_copy(update={
        "turns": turns,
        "agent_id": sanitize_text(conversation.agent_id) if conversation.agent_id else None,
        "metadata": sanitize_value(conversation.metadata),
    })


def sanitize_violation(violation: Violation) -> Violation:
    return violation.model_copy(update={
        "evidence": sanitize_text(violation.evidence),
        "transcript_segment": sanitize_text(violation.transcript_segment),
        "explanation": sanitize_text(violation.explanation),
    })


def sanitize_analysis_result(result: AnalysisResult) -> AnalysisResult:
    return result.model_copy(update={
        "violations": [sanitize_violation(item) for item in result.violations],
    })


def sanitize_analysis_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Sanitize a response payload before rendering it in the dashboard."""
    return sanitize_analysis_result(AnalysisResult.model_validate(payload)).model_dump(mode="json")

