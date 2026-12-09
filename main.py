import sys

from ai_client import AIServiceError, create_ai_client
from config import ConfigError, load_config
from data_access import EventRepository
from dataset_store import DatasetError, DatasetStore
from event_manager import EventManager
from generator_factory import GeneratorFactory
from logging_setup import configure_logging
from prompt_builder import PromptBuilder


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

    # Check the dataset is readable before spending time on AI calls
    dataset_store = DatasetStore.from_config(config)
    try:
        dataset_store.get_records()
    except DatasetError as error:
        print(f"Dataset error: {error}")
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

    try:
        record = dataset_store.save(result, event)
    except DatasetError as error:
        print(f"\nThe image was generated but could not be saved: {error}")
        print(f"Details are in {config['logging']['log_file']}")
        return 1

    print("\nGeneration Result:")
    print("------------------")
    print(f"Group: {result.group}")

    if record["initial_filename"]:
        initial_path = dataset_store.get_image_path(record["initial_filename"])
        print(f"Initial prompt: {result.initial_prompt}")
        print(f"Initial image: {initial_path}")
        print(f"Feedback: {result.feedback}")
        print(f"Revised prompt: {result.prompt}")
    else:
        print(f"Prompt: {result.prompt}")

    print(f"Image: {dataset_store.get_image_path(record['filename'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
