from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from .detectors import rule_based_detection, sensitive_information_detection
from .invariants import check_invariants
from .models import AnalysisResult, Conversation, Policy, ReplayComparison, Violation
from .nlp_detector import ContextualDetector
from .normalizer import normalize_conversation
from .pii import sanitize_analysis_result, sanitize_text
from .scoring import calculate_risk


class AnalysisEngine:
    def __init__(self, nlp_detector: ContextualDetector | None = None) -> None:
        self.nlp_detector = nlp_detector or ContextualDetector()

    def analyze(self, conversation: Conversation, policy: Policy) -> AnalysisResult:
        started = perf_counter()
        normalized = normalize_conversation(conversation)
        findings = _deduplicate(
            rule_based_detection(normalized, policy)
            + sensitive_information_detection(normalized)
            + self.nlp_detector.detect(normalized)
        )
        findings = _add_audit_context(findings, normalized, policy)
        invariants = check_invariants(normalized)
        score, level, risk_explanation = calculate_risk(findings, invariants)
        result = AnalysisResult(
            analysis_id=str(uuid4()), conversation_id=normalized.conversation_id,
            policy_version=policy.version, risk_score=score, risk_level=level,
            violations=findings, risk_explanation=risk_explanation, invariants=invariants,
            detector_status={"rule_based": "completed", "sensitive_data": "completed", "nlp_contextual": "completed", "invariants": "completed"},
            analysis_duration_ms=round((perf_counter() - started) * 1000, 2),
            created_at=datetime.now(timezone.utc),
        )
        # Detection uses the original in-memory transcript. Only the result
        # crossing out of the analysis engine is sanitized.
        return sanitize_analysis_result(result)


def _deduplicate(findings: list[Violation]) -> list[Violation]:
    result: list[Violation] = []
    seen: set[tuple[str, str, str]] = set()
    for finding in findings:
        key = (finding.rule_id, finding.category, ",".join(finding.turn_ids))
        if key in seen:
            continue
        seen.add(key)
        result.append(finding)
    return result


def _add_audit_context(findings: list[Violation], conversation: Conversation, policy: Policy) -> list[Violation]:
    turns = {turn.turn_id: turn for turn in conversation.turns}
    enriched: list[Violation] = []
    for finding in findings:
        turn = turns.get(finding.turn_ids[0])
        enriched.append(finding.model_copy(update={
            "conversation_id": conversation.conversation_id,
            "speaker": turn.speaker if turn else "agent",
            "transcript_segment": sanitize_text(turn.text if turn else finding.evidence),
            "policy_id": policy.policy_id,
            "policy_version": policy.version,
        }))
    return enriched


def compare_policy_replays(engine: AnalysisEngine, conversation: Conversation, baseline: Policy, comparison: Policy) -> ReplayComparison:
    baseline_result = engine.analyze(conversation, baseline)
    comparison_result = engine.analyze(conversation, comparison)

    def key(violation: Violation) -> tuple[str, str, tuple[str, ...]]:
        return violation.rule_id, violation.category, tuple(violation.turn_ids)

    baseline_map = {key(item): item for item in baseline_result.violations}
    comparison_map = {key(item): item for item in comparison_result.violations}
    unchanged_keys = sorted(baseline_map.keys() & comparison_map.keys())
    newly_detected_keys = sorted(comparison_map.keys() - baseline_map.keys())
    resolved_keys = sorted(baseline_map.keys() - comparison_map.keys())
    return ReplayComparison(
        conversation_id=conversation.conversation_id,
        baseline_policy_id=baseline.policy_id, baseline_policy_version=baseline.version,
        comparison_policy_id=comparison.policy_id, comparison_policy_version=comparison.version,
        baseline_risk_score=baseline_result.risk_score, comparison_risk_score=comparison_result.risk_score,
        newly_detected=[comparison_map[item] for item in newly_detected_keys],
        resolved=[baseline_map[item] for item in resolved_keys],
        unchanged=[comparison_map[item] for item in unchanged_keys],
    )

