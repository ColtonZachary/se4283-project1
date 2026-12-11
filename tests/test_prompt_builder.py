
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
    assert "a tornado touching down" in prompt
    assert "A tornado touching down" not in prompt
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
    assert "a tornado touching down" in prompt
    assert "A tornado touching down" not in prompt
    assert "Oklahoma" in prompt
    assert "Stormy" in prompt
    assert "Spring" in prompt


def test_prompts_lowercase_description_first_letter():
    builder = PromptBuilder()

    event = make_event()
    event["description"] = "Tornado approaching a rural town"

    basic = builder.build_basic_prompt(event)
    context = builder.build_context_prompt(event)

    assert "depicting tornado approaching" in basic
    assert "depicting tornado approaching" in context


def test_prompts_keep_already_lowercase_description():
    builder = PromptBuilder()

    event = make_event()
    event["description"] = "a tornado touching down"

    assert "depicting a tornado touching down" in \
        builder.build_basic_prompt(event)
    assert "depicting a tornado touching down" in \
        builder.build_context_prompt(event)


def test_context_prompt_requires_context():
    builder = PromptBuilder()

    event = make_event()
    del event["context"]

    with pytest.raises(ValueError):
        builder.build_context_prompt(event)


def test_prompt_request_includes_event_and_context():
    request = PromptBuilder().build_prompt_request(make_event())

    for expected in ("A tornado touching down", "Oklahoma", "2026-05-14",
                     "Afternoon", "Stormy", "Spring"):
        assert expected in request


def test_analysis_instructions_include_event_and_context():
    instructions = PromptBuilder().build_analysis_instructions(make_event())

    assert "A tornado touching down" in instructions
    assert "Stormy" in instructions


def test_revision_request():
    builder = PromptBuilder()

    original_prompt = "Generate an image of a tornado."
    feedback = "The tornado should be larger and more realistic."

    request = builder.build_revision_request(
        make_event(),
        original_prompt,
        feedback
    )

    assert original_prompt in request
    assert feedback in request
    assert "Oklahoma" in request


@pytest.mark.parametrize("raw, expected", [
    ("A funnel cloud", "A funnel cloud"),
    ('  "A funnel cloud"  ', "A funnel cloud"),
    ("Prompt: A funnel cloud", "A funnel cloud"),
    ("Revised prompt: 'A funnel cloud'", "A funnel cloud"),
    ("Image generation prompt: A funnel cloud", "A funnel cloud"),
    ("", ""),
    (None, ""),
])
def test_clean_llm_prompt(raw, expected):
    assert PromptBuilder.clean_llm_prompt(raw) == expected
