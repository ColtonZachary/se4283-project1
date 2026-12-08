class PromptBuilder:

    def build_basic_prompt(self, event):
        """Group A: basic event information only, no context."""
        return (
            f"Generate an image depicting {event['description']} "
            f"Location: {event['location']}. "
            f"Date: {event['date']}. "
            f"Time of day: {event['time']}."
        )

    def build_context_prompt(self, event):
        """Groups B and C: basic event information plus verified context."""
        context = event.get("context")

        if not isinstance(context, dict) or not any(context.values()):
            raise ValueError(
                "Event has no contextual information; "
                "Groups B and C require a 'context' section"
            )

        context_lines = " ".join(
            f"{key.replace('_', ' ').capitalize()}: {value}."
            for key, value in context.items()
            if value
        )

        return (
            f"Generate a realistic image depicting {event['description']} "
            f"Location: {event['location']}. "
            f"Date: {event['date']}. "
            f"Time of day: {event['time']}. "
            f"{context_lines} "
            "Pay attention to environmental details, lighting, "
            "and atmospheric conditions."
        )

    def revise_prompt(self, original_prompt, feedback):
        return (
            f"{original_prompt}\n"
            f"Additional improvements based on feedback: {feedback}"
        )
