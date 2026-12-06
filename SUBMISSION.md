# VoiceGuard AI — Yubi Engineering Campus Challenge

## Problem addressed

VoiceGuard AI audits autonomous voice-agent conversations for safety and policy violations. It combines deterministic checks, sensitive-information detection, a small contextual NLP classifier, cross-turn invariants, explainable risk scoring, policy versioning, historical re-evaluation, audit persistence, regression tests, and workload benchmarking.

## Why this design

The analysis engine is independent of FastAPI and Streamlit. High-impact rules such as OTP and password handling are deterministic. ML provides contextual signals where language varies, but never hides the evidence or replaces invariant checks.

## Limitations

The initial dataset is synthetic and small. The service analyzes transcripts, not raw audio. Supported transcript PII types are sanitized before analysis results are persisted or displayed, but this is not a complete DLP system and requires domain review, larger multilingual data, calibration, and operational security review before production use.

See `README.md` for setup and commands.

## AI assistance audit log

AI assistance was used for implementation and review. One actual flaw was identified during the independent audit: the first implementation masked sensitive values in `evidence` but left raw values in `transcript_segment` and SQLite conversation payloads. The correction centralized sanitization, applied it before persistence/API/dashboard output, added a startup migration for older rows, and added privacy regression tests. A follow-up test exposed that older SQLite analyses lacked the newer `risk_explanation` field; the migration was corrected to supply the derived field before validation. These are documented implementation incidents, not fabricated benchmark results.

