import re


def segment_text(text: str) -> list[str]:
    """Split a transcript turn into simple sentence-sized units.

    This intentionally avoids downloading a language model. It is predictable
    for the synthetic English dataset and can later be replaced by spaCy's
    sentence segmenter without changing the analysis API.
    """
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]


def segment_conversation(turns: list[dict[str, str]]) -> list[dict[str, str]]:
    segments: list[dict[str, str]] = []
    for turn in turns:
        for index, sentence in enumerate(segment_text(turn["text"]), start=1):
            segments.append({"turn_id": turn.get("turn_id", ""), "segment_number": str(index), "speaker": turn["speaker"], "text": sentence})
    return segments

