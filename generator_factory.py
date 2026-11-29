from image_generator import (
    GroupAGenerator,
    GroupBGenerator,
    GroupCGenerator
)


class GeneratorFactory:

    @staticmethod
    def create_generator(group, prompt_builder):

        generators = {
            "A": GroupAGenerator,
            "B": GroupBGenerator,
            "C": GroupCGenerator
        }

        if group not in generators:
            raise ValueError("Invalid generation group")

        return generators[group](prompt_builder)