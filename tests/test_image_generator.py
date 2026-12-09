
import pytest

from ai_client import AIClient, AIServiceError
from image_generator import (
    GenerationResult,
    GroupAGenerator,
    GroupBGenerator,
    GroupCGenerator,
)
from prompt_builder import PromptBuilder


class FakeAIClient(AIClient):
    """Records every call; returns scripted text replies."""

    def __init__(self, text_replies=None, feedback="The sky is too bright.",
                 fail_on=None):
        self.text_replies = list(text_replies or [])
        self.feedback = feedback
        self.fail_on = fail_on
        self.calls = []

    def _check(self, name):
        if self.fail_on == name:
            raise AIServiceError(f"{name} failed")

    def generate_image(self, prompt):
        self.calls.append(("generate_image", prompt))
        self._check("generate_image")
        count = sum(1 for c in self.calls if c[0] == "generate_image")
        return f"image-{count}".encode()

    def generate_text(self, prompt):
        self.calls.append(("generate_text", prompt))
        self._check("generate_text")
        return self.text_replies.pop(0) if self.text_replies else ""

    def analyze_image(self, image_bytes, instructions):
        self.calls.append(("analyze_image", image_bytes, instructions))
        self._check("analyze_image")
        return self.feedback

    def names(self):
        return [call[0] for call in self.calls]


def make_event():
    return {
        "event_id": 7,
        "name": "Tornado",
        "description": "A tornado approaching a rural town.",
        "location": "Oklahoma",
        "date": "2026-05-14",
        "time": "Afternoon",
        "context": {"weather": "Stormy", "season": "Spring"},
    }


# --- Group A ---------------------------------------------------------------

def test_group_a_generates_image_from_basic_prompt():
    ai = FakeAIClient()

    result = GroupAGenerator(PromptBuilder(), ai).generate(make_event())

    assert isinstance(result, GenerationResult)
    assert result.group == "A"
    assert result.event_id == 7
    assert result.image == b"image-1"
    assert result.prompt == PromptBuilder().build_basic_prompt(make_event())
    assert result.feedback is None


def test_group_a_does_not_use_llm_or_context():
    ai = FakeAIClient()

    result = GroupAGenerator(PromptBuilder(), ai).generate(make_event())

    assert ai.names() == ["generate_image"]
    assert "Stormy" not in result.prompt


# --- Group B ---------------------------------------------------------------

def test_group_b_uses_llm_written_prompt():
    ai = FakeAIClient(text_replies=['Prompt: "A dark funnel cloud over farms"'])

    result = GroupBGenerator(PromptBuilder(), ai).generate(make_event())

    assert ai.names() == ["generate_text", "generate_image"]
    # The LLM was given the event and its context...
    llm_request = ai.calls[0][1]
    assert "A tornado approaching a rural town." in llm_request
    assert "Stormy" in llm_request
    # ...and its cleaned reply was sent to the image model.
    assert result.prompt == "A dark funnel cloud over farms"
    assert ai.calls[1] == ("generate_image", "A dark funnel cloud over farms")
    assert result.group == "B"
    assert result.image == b"image-1"


def test_group_b_falls_back_to_template_when_llm_returns_nothing():
    ai = FakeAIClient(text_replies=["   "])

    result = GroupBGenerator(PromptBuilder(), ai).generate(make_event())

    assert result.prompt == PromptBuilder().build_context_prompt(make_event())


def test_group_b_requires_context():
    event = make_event()
    del event["context"]

    with pytest.raises(ValueError):
        GroupBGenerator(PromptBuilder(), FakeAIClient()).generate(event)


# --- Group C ---------------------------------------------------------------

def test_group_c_runs_exactly_one_feedback_cycle():
    ai = FakeAIClient(text_replies=["initial prompt", "revised prompt"])

    result = GroupCGenerator(PromptBuilder(), ai).generate(make_event())

    assert ai.names() == [
        "generate_text",    # Group B prompt
        "generate_image",   # initial image
        "analyze_image",    # feedback
        "generate_text",    # revised prompt
        "generate_image",   # improved image
    ]
    assert result.group == "C"


def test_group_c_analyzes_initial_image_and_revises_with_feedback():
    ai = FakeAIClient(text_replies=["initial prompt", "revised prompt"],
                      feedback="Add more storm clouds.")

    result = GroupCGenerator(PromptBuilder(), ai).generate(make_event())

    _, analyzed_image, instructions = ai.calls[2]
    assert analyzed_image == b"image-1"
    assert "Stormy" in instructions

    revision_request = ai.calls[3][1]
    assert "initial prompt" in revision_request
    assert "Add more storm clouds." in revision_request

    assert ai.calls[4] == ("generate_image", "revised prompt")


def test_group_c_result_keeps_both_images_and_prompts():
    ai = FakeAIClient(text_replies=["initial prompt", "revised prompt"],
                      feedback="Add more storm clouds.")

    result = GroupCGenerator(PromptBuilder(), ai).generate(make_event())

    assert result.initial_prompt == "initial prompt"
    assert result.initial_image == b"image-1"
    assert result.feedback == "Add more storm clouds."
    assert result.prompt == "revised prompt"
    assert result.image == b"image-2"


def test_group_c_reuses_initial_prompt_when_revision_is_empty():
    ai = FakeAIClient(text_replies=["initial prompt", ""])

    result = GroupCGenerator(PromptBuilder(), ai).generate(make_event())

    assert result.prompt == "initial prompt"


# --- Errors ----------------------------------------------------------------

@pytest.mark.parametrize("generator_class", [
    GroupAGenerator, GroupBGenerator, GroupCGenerator
])
def test_image_service_failure_propagates(generator_class):
    ai = FakeAIClient(text_replies=["p", "p"], fail_on="generate_image")

    with pytest.raises(AIServiceError):
        generator_class(PromptBuilder(), ai).generate(make_event())


def test_group_c_analysis_failure_propagates():
    ai = FakeAIClient(text_replies=["p"], fail_on="analyze_image")

    with pytest.raises(AIServiceError):
        GroupCGenerator(PromptBuilder(), ai).generate(make_event())
