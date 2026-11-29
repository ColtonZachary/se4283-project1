
from prompt_builder import PromptBuilder


def test_build_basic_prompt():
    builder = PromptBuilder()

    event = {
        "name": "Tornado",
        "description": "A tornado touching down",
        "location": "Oklahoma",
        "weather": "Stormy",
        "time": "Afternoon"
    }

    prompt = builder.build_basic_prompt(event)

    assert isinstance(prompt, str)
    assert "A tornado touching down" in prompt
    assert "Oklahoma" in prompt


def test_build_context_prompt():
    builder = PromptBuilder()

    event = {
        "name": "Tornado",
        "description": "A tornado touching down",
        "location": "Oklahoma",
        "weather": "Stormy",
        "time": "Afternoon"
    }

    prompt = builder.build_context_prompt(event)

    assert isinstance(prompt, str)
    assert "A tornado touching down" in prompt
    assert "Oklahoma" in prompt
    assert "Stormy" in prompt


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
