class PromptBuilder:

    def build_basic_prompt(self, event):
        return (
            f"Generate an image depicting {event['description']} "
            f"The location is {event['location']}."
        )

    def build_context_prompt(self, event):
        return (
            f"Generate a realistic image depicting {event['description']} "
            f"Location: {event['location']}. "
            f"Weather conditions: {event['weather']}. "
            f"Time of day: {event['time']}. "
            "Pay attention to environmental details, lighting, "
            "and atmospheric conditions."
        )

    def revise_prompt(self, original_prompt, feedback):
        return (
            f"{original_prompt}\n"
            f"Additional improvements based on feedback: {feedback}"
        )