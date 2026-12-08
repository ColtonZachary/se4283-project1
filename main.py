from data_access import EventRepository
from event_manager import EventManager
from prompt_builder import PromptBuilder
from generator_factory import GeneratorFactory


def main():

    # Initialize data access
    event_repository = EventRepository("data/events.json")

    # Initialize event management
    event_manager = EventManager(event_repository)

    # Initialize prompt builder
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
        raise ValueError("Invalid event information: " + "; ".join(errors))

    # Select generation group
    group = input("Select generation group (A, B, or C): ").upper()

    if group in ("B", "C") and not event_manager.has_context(event):
        raise ValueError(
            f"Group {group} needs contextual information, "
            f"but event {event_id} has none"
        )

    # Create appropriate generator
    generator = GeneratorFactory.create_generator(
        group,
        prompt_builder
    )

    # Generate prompt
    result = generator.generate(event)

    print("\nGeneration Result:")
    print("------------------")
    print(f"Group: {result['group']}")
    print(f"Prompt: {result['prompt']}")

    if result["feedback"]:
        print(f"Feedback: {result['feedback']}")


if __name__ == "__main__":
    main()
