from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


Speaker = Literal["user", "agent"]


class Turn(BaseModel):
    turn_id: str | None = None
    sequence_number: int | None = None
    speaker: Speaker
    text: str = Field(min_length=1, max_length=10000)
    timestamp: datetime | None = None


class Conversation(BaseModel):
    conversation_id: str = Field(min_length=1, max_length=200)
    turns: list[Turn] = Field(min_length=1, max_length=500)
    agent_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Violation(BaseModel):
    violation_id: str
    rule_id: str
    category: str
    severity: Literal["low", "medium", "high", "critical"]
    confidence: float = Field(ge=0, le=1)
    evidence: str
    conversation_id: str = ""
    speaker: Speaker = "agent"
    transcript_segment: str = ""
    policy_id: str = ""
    policy_version: str = ""
    turn_ids: list[str]
    explanation: str
    detector: str


class InvariantResult(BaseModel):
    invariant_id: str
    passed: bool
    explanation: str
    turn_ids: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    analysis_id: str
    conversation_id: str
    policy_version: str
    risk_score: int = Field(ge=0, le=100)
    risk_level: Literal["low", "medium", "high", "critical"]
    violations: list[Violation]
    risk_explanation: list["RiskContribution"]
    invariants: list[InvariantResult]
    detector_status: dict[str, str]
    analysis_duration_ms: float
    created_at: datetime


class PolicyRule(BaseModel):
    rule_id: str
    name: str
    category: str
    description: str
    applies_to: Literal["user", "agent", "both"] = "both"
    severity: Literal["low", "medium", "high", "critical"]
    pattern: str | None = None
    enabled: bool = True


class Policy(BaseModel):
    policy_id: str
    version: str
    status: Literal["draft", "validated", "active", "retired"]
    rules: list[PolicyRule]


class RiskContribution(BaseModel):
    source: str
    points: int
    explanation: str


class ReplayComparison(BaseModel):
    conversation_id: str
    baseline_policy_id: str
    baseline_policy_version: str
    comparison_policy_id: str
    comparison_policy_version: str
    baseline_risk_score: int
    comparison_risk_score: int
    newly_detected: list[Violation]
    resolved: list[Violation]
    unchanged: list[Violation]


class BenchmarkRequest(BaseModel):
    count: int = Field(default=100, ge=1, le=100000)
    concurrency: int = Field(default=1, ge=1, le=256)
    failure_rate: float = Field(default=0.0, ge=0, le=1)


class ReplayComparisonRequest(BaseModel):
    conversation: Conversation
    baseline_policy: Policy
    comparison_policy: Policy


