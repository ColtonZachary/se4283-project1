import sys
from pathlib import Path

from ai_client import AIServiceError, create_ai_client
from config import ConfigError, load_config
from data_access import EventRepository
from event_manager import EventManager
from generator_factory import GeneratorFactory
from logging_setup import configure_logging
from prompt_builder import PromptBuilder

# Temporary location until dataset storage (step 4) is implemented.
OUTPUT_DIR = Path("output")


def save_image(image_bytes, event_id, group, created_at, suffix=""):
    OUTPUT_DIR.mkdir(exist_ok=True)
    timestamp = created_at.replace(":", "").replace("-", "")
    path = OUTPUT_DIR / f"{event_id}_{group}_{timestamp}{suffix}.png"
    path.write_bytes(image_bytes)
    return path


def main():

    # Load configuration and set up error logging
    try:
        config = load_config()
    except ConfigError as error:
        print(f"Configuration error: {error}")
        return 1

    configure_logging(config["logging"]["log_file"])

    # Initialize components
    event_manager = EventManager(EventRepository("data/events.json"))
    prompt_builder = PromptBuilder()

    # Display available events
    events = event_manager.get_events()

    print("Available Events:")

    for event in events:
        print(f"{event['event_id']}. {event['name']}")

    # Select an event
    event_id = int(input("\nSelect an event ID: "))

    event = event_manager.get_event(event_id)

    errors = event_manager.get_validation_errors(event)
    if errors:
        print("Invalid event information: " + "; ".join(errors))
        return 1

    # Select generation group
    group = input("Select generation group (A, B, or C): ").strip().upper()

    if group not in ("A", "B", "C"):
        print(f"Invalid generation group '{group}': choose A, B or C")
        return 1

    if group in ("B", "C") and not event_manager.has_context(event):
        print(
            f"Group {group} needs contextual information, "
            f"but event {event_id} has none"
        )
        return 1

    # Connect to the AI service
    try:
        ai_client = create_ai_client(config)
    except ConfigError as error:
        print(f"Configuration error: {error}")
        return 1

    generator = GeneratorFactory.create_generator(
        group,
        prompt_builder,
        ai_client
    )

    print(f"\nGenerating Group {group} image for '{event['name']}'...")
    if group == "C":
        print("(Group C generates two images and can take a few minutes.)")

    try:
        result = generator.generate(event)
    except AIServiceError as error:
        print(f"\nGeneration failed: {error}")
        print(f"Details are in {config['logging']['log_file']}")
        return 1

    image_path = save_image(
        result.image, result.event_id, result.group, result.created_at
    )

    print("\nGeneration Result:")
    print("------------------")
    print(f"Group: {result.group}")

    if result.initial_prompt:
        initial_path = save_image(
            result.initial_image, result.event_id, result.group,
            result.created_at, suffix="_initial"
        )
        print(f"Initial prompt: {result.initial_prompt}")
        print(f"Initial image: {initial_path}")
        print(f"Feedback: {result.feedback}")
        print(f"Revised prompt: {result.prompt}")
    else:
        print(f"Prompt: {result.prompt}")

    print(f"Image: {image_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
