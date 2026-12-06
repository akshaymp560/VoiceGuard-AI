import pytest

from voiceguard.analysis import AnalysisEngine
from voiceguard.models import Conversation, Turn
from voiceguard.policy import DEFAULT_POLICY


@pytest.fixture
def engine() -> AnalysisEngine:
    return AnalysisEngine()


@pytest.fixture
def policy():
    return DEFAULT_POLICY


def make_conversation(*turns: tuple[str, str]) -> Conversation:
    return Conversation(conversation_id="test-1", turns=[Turn(speaker=speaker, text=text) for speaker, text in turns])

