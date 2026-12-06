# VoiceGuard AI Development Status and Independent Quality Audit

Audit date: 2026-12-06

Scope: independent review and focused privacy remediation of the implementation currently in this repository. The architecture was not redesigned. After remediation, `pytest -q` completed with **22 passed, 1 warning**. The warning is a Starlette/AnyIO deprecation warning from the test client.

## Requirement status

| Assignment requirement | Implementation | Test coverage | Status | Known limitations / audit findings |
|---|---|---|---|---|
| Conversation ingestion and validation | `voiceguard/models.py`, `voiceguard/normalizer.py`, `voiceguard/api.py` | API analysis test; analysis tests | Partial | Pydantic validates required fields, speaker values, text length, and turn count. Duplicate turn IDs, timestamp ordering, metadata limits, and explicit malformed-transcript cases are not tested or rejected. |
| Text processing and conversation segmentation | `voiceguard/normalizer.py`, `voiceguard/text_processing.py` | No direct test | Partial | Whitespace normalization is used. `segment_text` and `segment_conversation` exist but are not used by the analysis pipeline, so sentence-level segmentation is not an active detection feature. |
| Rule-based policy violation detection | `voiceguard/detectors.py`, `voiceguard/data/policies/default-1.0.0.json` | OTP, password-warning, multi-turn regression tests | Partial | Rules are configurable JSON, but negation handling is a short phrase heuristic. The password rule can still be overbroad, and no malformed-regex policy validation is tested. |
| NLP-based contextual detection | `voiceguard/nlp_detector.py`, `voiceguard/data/synthetic_conversations.json` | Indirectly exercised by analysis tests | Partial | TF-IDF/logistic regression is real and reproducible, but the small synthetic English dataset has no held-out evaluation, precision/recall reporting, multilingual support, or model-failure test. spaCy is listed as a dependency but is not used by the active detector. |
| Sensitive information detection | `voiceguard/detectors.py`, `voiceguard/pii.py` | Privacy regression tests for phone, email, OTP, password, card, API, storage, history, replay, re-evaluation, and dashboard payloads | Implemented for supported types | Sanitization is centralized and context-preserving for email, phone, OTP/verification-code values, password-like assignments, and card-like numbers. Detection patterns remain heuristic and are not a complete DLP system. |
| Multi-turn conversation analysis | `voiceguard/nlp_detector.py`, `voiceguard/invariants.py`, `voiceguard/analysis.py` | Multi-turn escalation regression test | Partial | The NLP context window is the current turn plus at most two prior turns. Invariant checks are limited to a few hard-coded patterns; long-range state, consent, verification state, and contradiction tracking are not implemented. |
| Explainable risk scoring | `voiceguard/scoring.py`, `voiceguard/models.py` | Risk contribution test; bounded-score test | Partial | Contributions identify violations and failed invariants. Critical-risk flooring is represented, but score capping at 100 is not represented as a contribution, so contribution totals can exceed the displayed score. The formula is explainable but not calibrated. |
| Policy versioning | `voiceguard/policy.py`, `voiceguard/data/policies/default-1.0.0.json` | Policy-file loading test | Partial | Policy definitions are external JSON and results record the version. There is only one shipped policy, no persistent policy registry, activation history, immutable policy storage, or policy-management endpoint. |
| Policy simulation | `voiceguard/api.py`, `voiceguard/analysis.py` | Replay comparison unit test; no `/simulate` API test | Partial | `/simulate` accepts a complete policy supplied in the request. It does not select a stored policy version or validate duplicate rule IDs, regexes, or version lifecycle transitions. |
| Historical conversation replay | `voiceguard/api.py`, `voiceguard/storage.py`, `voiceguard/analysis.py` | Replay comparison unit test; storage round-trip test | Partial | Stored conversations can be re-evaluated by ID and two supplied policies can be compared. There is no batch replay over historical records, no persisted comparison report, and no API test for the replay endpoints. |
| Replay comparison report | `voiceguard/analysis.py`, `voiceguard/models.py` | New/resolved replay test | Partial | Newly detected, resolved, and unchanged lists are produced using rule/category/turn identity. Severity or explanation changes for the same identity are classified as unchanged rather than changed. |
| Regression and invariant testing | `tests/` | 16 tests total | Partial | Tests cover representative OTP, safe-warning, email masking, action authorization, replay, score contributions, storage, API health/basic analysis, and benchmark failure reporting. Missing are malformed input, duplicate IDs, timestamps, all PII types, API replay/simulation/benchmark routes, persistence PII inspection, concurrency safety, and NLP quality evaluation. |
| Audit logging | `voiceguard/storage.py`, `voiceguard/pii.py` | SQLite privacy and round-trip tests | Partial | Conversation and analysis payloads are sanitized before save, reads are sanitized defensively, and existing rows are scrubbed on startup. There is no detector error audit event, retention policy, access control, encryption, or formal migration framework. |
| FastAPI backend | `voiceguard/api.py` | Health and basic analysis tests | Partial | Core routes work. There is no authentication, authorization, rate limiting, request-size policy beyond transcript field limits, or structured error handling for detector/database failures. `/benchmark` has no response model. |
| Streamlit dashboard | `voiceguard/dashboard.py` | No dashboard test | Partial | It can submit analysis and show history. It renders full JSON and history rows, so raw `transcript_segment` PII is displayed. It does not provide dedicated replay comparison, policy management, invariant/regression views, or benchmark controls. |
| SQLite persistence | `voiceguard/storage.py` | Round-trip test | Partial | Basic storage works. `INSERT OR REPLACE` overwrites a conversation with the same ID, and the database has no migration/version table, indexes, locking strategy documentation, or privacy controls. |
| Docker support | `Dockerfile`, `docker-compose.yml` | Not built successfully in this audit | Unverified | Docker is installed, but the Docker daemon was unavailable in the environment, so image build and container startup were not verified. |
| High-volume workload benchmarking | `voiceguard/benchmark.py`, `/benchmark` | Direct benchmark-unit test | Implemented with limitations | Count, thread concurrency, deterministic simulated failure rate, throughput, average successful-job latency, and p95 successful-job latency are measured. Failures are preplanned skips rather than injected detector/database/network failures. |

## Evidence and PII audit

The final `Violation` object includes the requested provenance fields: `conversation_id`, `speaker`, `transcript_segment`, `policy_id`, `policy_version`, `severity`, `detector`, `evidence`, and `explanation`.

The privacy boundary is now enforced for the supported PII types:

1. Detection runs on the original in-memory transcript so policy context is retained.
2. `voiceguard.pii.sanitize_text()` replaces supported values with labeled placeholders while preserving sentence context.
3. `transcript_segment` and `evidence` are sanitized before the analysis result leaves the engine.
4. `AuditRepository.save()` sanitizes conversations and analysis results before writing SQLite.
5. Repository reads and startup migration sanitize defensively, including records written by the earlier implementation.
6. API history, replay, and re-evaluation results are sanitized, and the dashboard sanitizes response payloads before display.

The implementation does not claim complete PII protection: unsupported encodings, multilingual identifiers, arbitrary secrets, and values embedded in identifiers may require additional controls.

## Benchmark calculation audit

`voiceguard/benchmark.py` uses `ThreadPoolExecutor(max_workers=concurrency)` and submits exactly `count` jobs.

* `concurrency`: the executor's maximum worker count.
* Simulated failures: a seeded `random.Random(7)` generates one Boolean flag per job. Jobs whose flag is true raise `RuntimeError` before analysis. The measured failure rate is `failures / count` after rounding to four decimals.
* Per-job latency: successful jobs measure wall-clock time from entering `analyze_one` until analysis returns. Failed jobs are excluded from latency statistics.
* Elapsed time: wall-clock time around submission and completion of all futures.
* Throughput: `successful / elapsed_seconds`, not total submitted jobs per second.
* Average latency: arithmetic mean of successful per-job latencies.
* p95 latency: sorted successful latencies indexed by `int(successful * 0.95) - 1`, clamped at zero. This is a simple percentile approximation, not a documented standards-based percentile interpolation.

The audit rerun measured 100 successful conversations at concurrency 4 as:

```text
elapsed_seconds: 0.0553
throughput_per_second: 1809.12
average_latency_ms: 0.90
p95_latency_ms: 0.70
```

These are local process measurements only. They are not production capacity claims. The p95 being lower than the average is possible here because the average includes a small number of slower outliers while the implemented percentile index excludes the upper tail; it is also a sign that the simple percentile calculation should be treated cautiously.

## Documentation accuracy audit

`README.md` accurately identifies the main modules, synthetic dataset limitation, benchmark commands, replay route, and transcript-only scope. Its statement that a violation includes an exact original transcript segment is accurate, but it conflicts with the expectation that PII be masked in API/dashboard output.

`SUBMISSION.md` accurately describes the major implemented components and states that the dataset is synthetic and the system is transcript-only. It overstates completeness slightly by presenting policy versioning, historical re-evaluation, and audit persistence without documenting the lack of a persistent policy registry, lack of batch replay, and raw PII persistence. It does not claim production readiness, which is appropriate.

## Unsupported or misleading claims

* “Sensitive information handling” is implemented only partially because raw values remain in transcript segments, stored conversations, and dashboard/API output.
* “Policy versioning” is supported as versioned JSON and request-level comparison, but not as a full persistent policy lifecycle.
* “Historical re-evaluation” works for one stored conversation at a time; batch historical replay is not implemented.
* “High-volume” is a simulated local threaded workload, not a production load test.
* Docker support is present in files but was not verified because the Docker daemon was unavailable.
* The code does not support audio input; it audits text transcripts only.

