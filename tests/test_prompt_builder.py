
import pytest

from prompt_builder import PromptBuilder


def make_event():
    return {
        "name": "Tornado",
        "description": "A tornado touching down",
        "location": "Oklahoma",
        "date": "2026-05-14",
        "time": "Afternoon",
        "context": {
            "weather": "Stormy",
            "season": "Spring"
        }
    }


def test_build_basic_prompt():
    builder = PromptBuilder()

    prompt = builder.build_basic_prompt(make_event())

    assert isinstance(prompt, str)
    assert "A tornado touching down" in prompt
    assert "Oklahoma" in prompt
    assert "2026-05-14" in prompt
    assert "Afternoon" in prompt


def test_basic_prompt_excludes_context():
    builder = PromptBuilder()

    prompt = builder.build_basic_prompt(make_event())

    assert "Stormy" not in prompt
    assert "Spring" not in prompt


def test_build_context_prompt():
    builder = PromptBuilder()

    prompt = builder.build_context_prompt(make_event())

    assert isinstance(prompt, str)
    assert "A tornado touching down" in prompt
    assert "Oklahoma" in prompt
    assert "Stormy" in prompt
    assert "Spring" in prompt


def test_context_prompt_requires_context():
    builder = PromptBuilder()

    event = make_event()
    del event["context"]

    with pytest.raises(ValueError):
        builder.build_context_prompt(event)


def test_revise_prompt():
    builder = PromptBuilder()

    original_prompt = "Generate an image of a tornado."
    feedback = "The tornado should be larger and more realistic."

    revised_prompt = builder.revise_prompt(
        original_prompt,
        feedback
    )

    assert isinstance(revised_prompt, str)
    assert revised_prompt != original_prompt
    assert feedback in revised_prompt
