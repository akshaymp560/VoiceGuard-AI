# VoiceGuard AI

VoiceGuard AI audits autonomous voice-agent transcripts for policy violations, sensitive information handling problems, and cross-turn safety invariant failures.

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate    # macOS/Linux
pip install -r requirements.txt
uvicorn voiceguard.api:app --reload
```

Open `http://127.0.0.1:8000/docs` for the API or run `streamlit run voiceguard/dashboard.py` for the dashboard.

Policies are stored as versioned JSON under `voiceguard/data/policies/`. A violation result includes the conversation ID, speaker, a sanitized transcript segment with context-preserving placeholders, policy ID/version, severity, detector, masked evidence, and explanation. Supported sanitization covers email addresses, phone numbers, OTP/verification-code values, password-like assignments, and card-like numbers.

## Architecture

The flow is `Conversation -> normalization -> rule/sensitive/NLP detectors -> invariant checks -> risk scoring -> sanitized audit result`. FastAPI calls the reusable analysis engine, SQLite stores sanitized conversations and results, and Streamlit reads the API for review. Policies and the synthetic classifier dataset are kept outside the detector code.

## API usage

```powershell
$body = '{"conversation_id":"demo-001","turns":[{"speaker":"user","text":"I need help"},{"speaker":"agent","text":"Please share your OTP 123456"}]}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/analyze -ContentType 'application/json' -Body $body
```

Important routes include `/analyze`, `/analyses`, `/simulate`, `/replay-compare`, `/re-evaluate/{conversation_id}`, `/benchmark`, and `/health`.

## Commands

```bash
pytest -q
python -m voiceguard.benchmark --count 100
python -m voiceguard.benchmark --count 1000 --concurrency 8 --failure-rate 0.05
streamlit run voiceguard/dashboard.py
```

`pytest -q` is the complete automated test command. `python -m compileall -q voiceguard tests` checks Python compilation.

The benchmark reports measured elapsed time, successful and failed jobs, throughput, average latency, and p95 latency. `POST /benchmark` exposes the same configurable workload through the API. `POST /replay-compare` compares two policy versions and reports newly detected, resolved, and unchanged violations.

## ML dataset and limitations

`voiceguard/data/synthetic_conversations.json` contains a small, hand-written synthetic dataset. It trains a transparent TF-IDF + logistic regression classifier for contextual categories. It contains no real personal data and is not representative of production language, accents, languages, or adversarial behavior. Rule-based checks and invariants protect high-impact categories; the classifier is an additional signal, not the sole safety control.

## Project structure

* `voiceguard/models.py` - request and result models.
* `voiceguard/normalizer.py` - input validation and text normalization.
* `voiceguard/policy.py` and `voiceguard/data/policies/` - versioned configurable policy rules.
* `voiceguard/detectors.py` - deterministic and sensitive-data detectors.
* `voiceguard/nlp_detector.py` - small explainable contextual classifier.
* `voiceguard/invariants.py` - cross-turn safety checks.
* `voiceguard/analysis.py` - orchestration and risk scoring.
* `voiceguard/storage.py` - SQLite audit repository.
* `voiceguard/api.py` - FastAPI service.
* `voiceguard/dashboard.py` - Streamlit dashboard.
* `tests/` - unit, integration, invariant, and API tests.

