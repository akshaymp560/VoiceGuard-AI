import json
import sqlite3
from pathlib import Path

from .models import AnalysisResult, Conversation
from .pii import sanitize_analysis_result, sanitize_conversation


class AuditRepository:
    def __init__(self, database_path: str = "voiceguard.db") -> None:
        self.database_path = database_path
        parent = Path(database_path).parent
        if parent != Path("."):
            parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS conversations (conversation_id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS analyses (analysis_id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, policy_version TEXT NOT NULL, risk_score INTEGER NOT NULL, risk_level TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL)")
            self._sanitize_existing_rows(db)

    def _sanitize_existing_rows(self, db: sqlite3.Connection) -> None:
        """Migrate records written by older versions before returning data."""
        for row in db.execute("SELECT conversation_id, payload FROM conversations").fetchall():
            conversation = sanitize_conversation(Conversation.model_validate_json(row["payload"]))
            db.execute("UPDATE conversations SET payload = ? WHERE conversation_id = ?", (conversation.model_dump_json(), row["conversation_id"]))
        for row in db.execute("SELECT analysis_id, payload FROM analyses").fetchall():
            payload = json.loads(row["payload"])
            # Older audit rows predate the risk explanation field. It is a
            # derived field, so an empty list is a safe backward-compatible
            # migration before Pydantic validation and sanitization.
            payload.setdefault("risk_explanation", [])
            result = sanitize_analysis_result(AnalysisResult.model_validate(payload))
            db.execute("UPDATE analyses SET payload = ? WHERE analysis_id = ?", (result.model_dump_json(), row["analysis_id"]))

    def save(self, conversation: Conversation, result: AnalysisResult) -> None:
        safe_conversation = sanitize_conversation(conversation)
        safe_result = sanitize_analysis_result(result)
        with self._connect() as db:
            db.execute("INSERT OR REPLACE INTO conversations VALUES (?, ?)", (safe_conversation.conversation_id, safe_conversation.model_dump_json()))
            db.execute("INSERT OR REPLACE INTO analyses VALUES (?, ?, ?, ?, ?, ?, ?)", (safe_result.analysis_id, safe_result.conversation_id, safe_result.policy_version, safe_result.risk_score, safe_result.risk_level, safe_result.model_dump_json(), safe_result.created_at.isoformat()))

    def get_analysis(self, analysis_id: str) -> AnalysisResult | None:
        with self._connect() as db:
            row = db.execute("SELECT payload FROM analyses WHERE analysis_id = ?", (analysis_id,)).fetchone()
        return sanitize_analysis_result(AnalysisResult.model_validate_json(row["payload"])) if row else None

    def list_analyses(self, limit: int = 50) -> list[AnalysisResult]:
        with self._connect() as db:
            rows = db.execute("SELECT payload FROM analyses ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [sanitize_analysis_result(AnalysisResult.model_validate_json(row["payload"])) for row in rows]

    def get_conversation(self, conversation_id: str) -> Conversation | None:
        with self._connect() as db:
            row = db.execute("SELECT payload FROM conversations WHERE conversation_id = ?", (conversation_id,)).fetchone()
        return sanitize_conversation(Conversation.model_validate_json(row["payload"])) if row else None

