import os

from fastapi import FastAPI, HTTPException

from .analysis import AnalysisEngine, compare_policy_replays
from .benchmark import run as run_benchmark
from .models import AnalysisResult, BenchmarkRequest, Conversation, Policy, ReplayComparison, ReplayComparisonRequest
from .policy import DEFAULT_POLICY
from .storage import AuditRepository


app = FastAPI(title="VoiceGuard AI", version="1.0.0")
engine = AnalysisEngine()
repository = AuditRepository(os.getenv("VOICEGUARD_DB", "voiceguard.db"))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalysisResult)
def analyze(conversation: Conversation) -> AnalysisResult:
    result = engine.analyze(conversation, DEFAULT_POLICY)
    repository.save(conversation, result)
    return result


@app.get("/analyses/{analysis_id}", response_model=AnalysisResult)
def get_analysis(analysis_id: str) -> AnalysisResult:
    result = repository.get_analysis(analysis_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return result


@app.get("/analyses", response_model=list[AnalysisResult])
def list_analyses(limit: int = 50) -> list[AnalysisResult]:
    return repository.list_analyses(min(max(limit, 1), 200))


@app.get("/policies", response_model=list[Policy])
def list_policies() -> list[Policy]:
    return [DEFAULT_POLICY]


@app.post("/simulate", response_model=AnalysisResult)
def simulate(conversation: Conversation, policy: Policy) -> AnalysisResult:
    if policy.status not in ("draft", "validated", "active"):
        raise HTTPException(status_code=400, detail="Only draft, validated, or active policies can be simulated")
    return engine.analyze(conversation, policy)


@app.post("/replay-compare", response_model=ReplayComparison)
def replay_compare(request: ReplayComparisonRequest) -> ReplayComparison:
    return compare_policy_replays(engine, request.conversation, request.baseline_policy, request.comparison_policy)


@app.post("/benchmark")
def benchmark(request: BenchmarkRequest) -> dict[str, float | int]:
    return run_benchmark(request.count, request.concurrency, request.failure_rate)


@app.post("/re-evaluate/{conversation_id}", response_model=AnalysisResult)
def re_evaluate(conversation_id: str, policy: Policy | None = None) -> AnalysisResult:
    conversation = repository.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    selected_policy = policy or DEFAULT_POLICY
    result = engine.analyze(conversation, selected_policy)
    repository.save(conversation, result)
    return result

