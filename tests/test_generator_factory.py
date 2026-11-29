
import pytest

from generator_factory import GeneratorFactory
from prompt_builder import PromptBuilder
from image_generator import (
    GroupAGenerator,
    GroupBGenerator,
    GroupCGenerator
)


def test_create_group_a_generator():
    builder = PromptBuilder()

    generator = GeneratorFactory.create_generator("A", builder)

    assert isinstance(generator, GroupAGenerator)


def test_create_group_b_generator():
    builder = PromptBuilder()

    generator = GeneratorFactory.create_generator("B", builder)

    assert isinstance(generator, GroupBGenerator)


def test_create_group_c_generator():
    builder = PromptBuilder()

    generator = GeneratorFactory.create_generator("C", builder)

    assert isinstance(generator, GroupCGenerator)


def test_create_invalid_generator():
    builder = PromptBuilder()

    with pytest.raises(ValueError):
        GeneratorFactory.create_generator("D", builder)
