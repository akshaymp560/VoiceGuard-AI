import re

from .models import Conversation, Turn


def normalize_conversation(conversation: Conversation) -> Conversation:
    """Assign stable turn IDs and preserve the original turn order."""
    normalized: list[Turn] = []
    for index, turn in enumerate(conversation.turns, start=1):
        text = re.sub(r"\s+", " ", turn.text).strip()
        normalized.append(turn.model_copy(update={
            "turn_id": turn.turn_id or f"{conversation.conversation_id}-t{index}",
            "sequence_number": index,
            "text": text,
        }))
    return conversation.model_copy(update={"turns": normalized})

