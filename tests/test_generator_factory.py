
import pytest

from generator_factory import GeneratorFactory
from prompt_builder import PromptBuilder
from image_generator import (
    GroupAGenerator,
    GroupBGenerator,
    GroupCGenerator
)

AI_CLIENT = object()  # the factory only passes it through


@pytest.mark.parametrize("group, expected", [
    ("A", GroupAGenerator),
    ("B", GroupBGenerator),
    ("C", GroupCGenerator),
])
def test_create_generator(group, expected):
    builder = PromptBuilder()

    generator = GeneratorFactory.create_generator(group, builder, AI_CLIENT)

    assert type(generator) is expected
    assert generator.prompt_builder is builder
    assert generator.ai_client is AI_CLIENT


def test_create_invalid_generator():
    with pytest.raises(ValueError):
        GeneratorFactory.create_generator("D", PromptBuilder(), AI_CLIENT)
