from abc import ABC, abstractmethod


class ImageGenerator(ABC):

    def __init__(self, prompt_builder):
        self.prompt_builder = prompt_builder

    @abstractmethod
    def generate(self, event):
        pass


class GroupAGenerator(ImageGenerator):

    def generate(self, event):
        prompt = self.prompt_builder.build_basic_prompt(event)

        return {
            "group": "A",
            "prompt": prompt,
            "feedback": None
        }


class GroupBGenerator(ImageGenerator):

    def generate(self, event):
        prompt = self.prompt_builder.build_context_prompt(event)

        return {
            "group": "B",
            "prompt": prompt,
            "feedback": None
        }


class GroupCGenerator(ImageGenerator):

    def generate(self, event):
        original_prompt = self.prompt_builder.build_context_prompt(event)

        # Placeholder for multimodal AI evaluation.
        feedback = "Improve environmental details and realism."

        revised_prompt = self.prompt_builder.revise_prompt(
            original_prompt,
            feedback
        )

        return {
            "group": "C",
            "prompt": revised_prompt,
            "feedback": feedback
        }