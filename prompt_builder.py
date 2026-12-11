import re


class PromptBuilder:
    """Builds every piece of text sent to the AI models.

    Keeping all prompt wording here means it can be tuned in one place
    without touching the generators.
    """

    MAX_PROMPT_WORDS = 100

    # --- Event details -----------------------------------------------------

    def _context_lines(self, event):
        context = event.get("context")

        if not isinstance(context, dict) or not any(context.values()):
            raise ValueError(
                "Event has no contextual information; "
                "Groups B and C require a 'context' section"
            )

        return [
            f"- {key.replace('_', ' ').capitalize()}: {value}"
            for key, value in context.items()
            if value
        ]

    def describe_event(self, event, include_context=True):
        """Plain-text summary of an event, used inside LLM requests."""
        lines = [
            f"Event: {event['description']}",
            f"Location: {event['location']}",
            f"Date: {event['date']}",
            f"Time of day: {event['time']}",
        ]

        if include_context:
            lines.append("Context:")
            lines.extend(self._context_lines(event))

        return "\n".join(lines)

    @staticmethod
    def _lowercase_first(text):
        """Lower-case the first letter so text reads mid-sentence."""
        if not text:
            return text
        return text[0].lower() + text[1:]

    # --- Group A -----------------------------------------------------------

    def build_basic_prompt(self, event):
        """Group A: basic event information only, no context."""
        return (
            f"Generate an image depicting "
            f"{self._lowercase_first(event['description'])} "
            f"Location: {event['location']}. "
            f"Date: {event['date']}. "
            f"Time of day: {event['time']}."
        )

    # --- Group B -----------------------------------------------------------

    def build_context_prompt(self, event):
        """Template prompt with context.

        Group B uses this as a fallback if the LLM returns nothing usable.
        """
        context_text = " ".join(
            line.lstrip("- ") + "." for line in self._context_lines(event)
        )

        return (
            f"Generate a realistic image depicting "
            f"{self._lowercase_first(event['description'])} "
            f"Location: {event['location']}. "
            f"Date: {event['date']}. "
            f"Time of day: {event['time']}. "
            f"{context_text} "
            "Pay attention to environmental details, lighting, "
            "and atmospheric conditions."
        )

    def build_prompt_request(self, event):
        """Instructions asking an LLM to write a Group B image prompt."""
        return (
            "You write prompts for a text-to-image model. Write one detailed "
            f"image-generation prompt of at most {self.MAX_PROMPT_WORDS} "
            "words that depicts the event below. Describe the scene, "
            "setting, weather, lighting and atmosphere so the image matches "
            "every detail given. Keep it realistic and suitable for all ages. "
            "Reply with only the prompt: no preamble, labels or quotes.\n\n"
            f"{self.describe_event(event)}"
        )

    # --- Group C -----------------------------------------------------------

    def build_analysis_instructions(self, event):
        """Instructions asking a vision model to critique a generated image."""
        return (
            "Compare this image with the event details below. List specific "
            "mismatches: wrong setting, weather, season, lighting or time "
            "of day, missing elements, or unrealistic details. If the image "
            "already matches well, say so. Be concise: at most 5 bullet "
            "points.\n\n"
            f"{self.describe_event(event)}"
        )

    def build_revision_request(self, event, original_prompt, feedback):
        """Instructions asking an LLM to revise a prompt using feedback."""
        return (
            "You write prompts for a text-to-image model. Revise the prompt "
            "below so the next image fixes the problems listed in the "
            "feedback while still matching the event details. Keep it at "
            f"most {self.MAX_PROMPT_WORDS} words, realistic and suitable for "
            "all ages. Reply with only the revised prompt: no preamble, "
            "labels or quotes.\n\n"
            f"{self.describe_event(event)}\n\n"
            f"Original prompt:\n{original_prompt}\n\n"
            f"Feedback:\n{feedback}"
        )

    # --- LLM output --------------------------------------------------------

    @staticmethod
    def clean_llm_prompt(text):
        """Strip labels and quotes an LLM sometimes wraps around a prompt."""
        if not text:
            return ""

        cleaned = text.strip()
        cleaned = re.sub(
            r"^(revised\s+)?(image[- ]generation\s+)?prompt\s*:\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = cleaned.strip().strip('"').strip("'").strip()

        return cleaned
