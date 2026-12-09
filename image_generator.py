"""Image generation strategies for Groups A, B and C (SRS 3.2.2-3.2.4)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

from logging_setup import get_logger

logger = get_logger("image_generator")


@dataclass
class GenerationResult:
    """Everything produced by one generation run.

    `prompt` and `image` are always the final ones. For Group C,
    `initial_prompt` and `initial_image` hold the first attempt and
    `feedback` holds the multimodal model's analysis of it.
    """
    event_id: int
    group: str
    prompt: str
    image: bytes
    feedback: str = None
    initial_prompt: str = None
    initial_image: bytes = None
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat(timespec="seconds")
    )


class ImageGenerator(ABC):

    def __init__(self, prompt_builder, ai_client):
        self.prompt_builder = prompt_builder
        self.ai_client = ai_client

    @abstractmethod
    def generate(self, event):
        """Return a GenerationResult for the event."""


class GroupAGenerator(ImageGenerator):
    """Basic event information only, no LLM and no context."""

    def generate(self, event):
        prompt = self.prompt_builder.build_basic_prompt(event)
        image = self.ai_client.generate_image(prompt)

        return GenerationResult(
            event_id=event["event_id"],
            group="A",
            prompt=prompt,
            image=image,
        )


class GroupBGenerator(ImageGenerator):
    """Event + context -> LLM-written prompt -> image."""

    def write_prompt(self, event):
        request = self.prompt_builder.build_prompt_request(event)
        prompt = self.prompt_builder.clean_llm_prompt(
            self.ai_client.generate_text(request)
        )

        if not prompt:
            logger.warning(
                "LLM returned an empty prompt for event %s; "
                "using the template context prompt instead",
                event["event_id"],
            )
            prompt = self.prompt_builder.build_context_prompt(event)

        return prompt

    def generate(self, event):
        prompt = self.write_prompt(event)
        image = self.ai_client.generate_image(prompt)

        return GenerationResult(
            event_id=event["event_id"],
            group="B",
            prompt=prompt,
            image=image,
        )


class GroupCGenerator(GroupBGenerator):
    """Group B, then exactly one analyse-and-revise cycle."""

    def generate(self, event):
        initial = super().generate(event)

        feedback = self.ai_client.analyze_image(
            initial.image,
            self.prompt_builder.build_analysis_instructions(event),
        ).strip()

        revision_request = self.prompt_builder.build_revision_request(
            event, initial.prompt, feedback
        )
        revised_prompt = self.prompt_builder.clean_llm_prompt(
            self.ai_client.generate_text(revision_request)
        )

        if not revised_prompt:
            logger.warning(
                "LLM returned an empty revised prompt for event %s; "
                "reusing the initial prompt",
                event["event_id"],
            )
            revised_prompt = initial.prompt

        improved_image = self.ai_client.generate_image(revised_prompt)

        return GenerationResult(
            event_id=event["event_id"],
            group="C",
            prompt=revised_prompt,
            image=improved_image,
            feedback=feedback,
            initial_prompt=initial.prompt,
            initial_image=initial.image,
        )
