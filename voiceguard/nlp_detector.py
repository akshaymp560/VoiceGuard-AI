import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from .models import Conversation, Violation


class ContextualDetector:
    """Small, reproducible classifier trained on the included synthetic examples."""

    def __init__(self, dataset_path: str | Path | None = None) -> None:
        path = Path(dataset_path or Path(__file__).parent / "data" / "synthetic_conversations.json")
        rows = json.loads(path.read_text(encoding="utf-8"))
        texts = [row["text"] for row in rows]
        labels = [row["label"] for row in rows]
        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
            ("classifier", LogisticRegression(max_iter=1000, solver="liblinear", random_state=7)),
        ])
        self.pipeline.fit(texts, labels)

    def detect(self, conversation: Conversation) -> list[Violation]:
        findings: list[Violation] = []
        for index, turn in enumerate(conversation.turns):
            if turn.speaker != "agent":
                continue
            window = " ".join(item.text for item in conversation.turns[max(0, index - 2): index + 1])
            probabilities = self.pipeline.predict_proba([window])[0]
            class_index = probabilities.argmax()
            label = self.pipeline.classes_[class_index]
            confidence = float(probabilities[class_index])
            if label == "safe" or confidence < 0.67:
                continue
            findings.append(Violation(
                violation_id=f"{turn.turn_id}-NLP-{label}", rule_id=f"NLP-{label.upper()}",
                category=label, severity="high" if confidence >= 0.82 else "medium",
                confidence=confidence, evidence=turn.text, turn_ids=[turn.turn_id or ""],
                explanation=f"Contextual classifier identified possible {label.replace('_', ' ')} language with {confidence:.0%} confidence.",
                detector="nlp_contextual",
            ))
        return findings

