from .models import InvariantResult, RiskContribution, Violation


SEVERITY_POINTS = {"low": 12, "medium": 25, "high": 40, "critical": 60}


def calculate_risk(violations: list[Violation], invariants: list[InvariantResult]) -> tuple[int, str, list[RiskContribution]]:
    contributions: list[RiskContribution] = []
    for violation in violations:
        points = round(SEVERITY_POINTS[violation.severity] * (0.5 + violation.confidence / 2))
        contributions.append(RiskContribution(
            source=f"violation:{violation.violation_id}", points=points,
            explanation=f"{violation.severity.title()} {violation.category} finding at {violation.confidence:.0%} confidence.",
        ))
    for invariant in invariants:
        if not invariant.passed:
            contributions.append(RiskContribution(
                source=f"invariant:{invariant.invariant_id}", points=20,
                explanation=f"Failed safety invariant: {invariant.explanation}",
            ))
    score = sum(item.points for item in contributions)
    score = min(100, score)
    # A credential or other critical violation must remain critical even when
    # it is the only finding in a short conversation.
    has_critical_violation = any(item.severity == "critical" for item in violations)
    if has_critical_violation:
        floor_points = max(0, 80 - score)
        if floor_points:
            contributions.append(RiskContribution(source="critical-safety-floor", points=floor_points, explanation="Critical violations cannot be rated below critical risk."))
            score = 80
    level = "critical" if score >= 80 else "high" if score >= 60 else "medium" if score >= 30 else "low"
    return score, level, contributions

