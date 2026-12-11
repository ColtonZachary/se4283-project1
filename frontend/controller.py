"""Connects the GUI to the core components.

Contains no Qt code, so everything here can be tested without a window.
"""

from dataclasses import dataclass
from pathlib import Path

from ai_client import AIClient, AIServiceError, create_ai_client
from config import PROJECT_ROOT, ConfigError
from data_access import EventRepository
from dataset_store import DatasetError, DatasetStore
from dataset_validator import DatasetValidator
from event_manager import EventManager
from generator_factory import GeneratorFactory
from logging_setup import get_logger
from prompt_builder import PromptBuilder

logger = get_logger("gui")

DEFAULT_EVENTS_FILE = PROJECT_ROOT / "data" / "events.json"

# What the user sees while each AI call runs, in the order the calls happen.
GENERATION_STEPS = {
    "A": ["Generating the image"],
    "B": ["Writing a detailed prompt", "Generating the image"],
    "C": [
        "Writing a detailed prompt",
        "Generating the first image",
        "Checking the image against the event",
        "Revising the prompt",
        "Generating the improved image",
    ],
}


class EventLoadError(ValueError):
    """An events file could not be loaded."""


@dataclass
class EventRow:
    event: dict
    errors: list
    has_context: bool

    @property
    def name(self):
        return str(self.event.get("name") or "Unnamed event")


class StatusAIClient(AIClient):
    """Wraps an AIClient and reports a status message before each call."""

    def __init__(self, client, steps, report):
        self.client = client
        self.steps = steps
        self.report = report
        self.calls = 0

    def _next_step(self):
        message = self.steps[min(self.calls, len(self.steps) - 1)]
        self.report(f"{message}...", self.calls, len(self.steps))
        self.calls += 1

    def generate_image(self, prompt):
        self._next_step()
        return self.client.generate_image(prompt)

    def generate_text(self, prompt):
        self._next_step()
        return self.client.generate_text(prompt)

    def analyze_image(self, image_bytes, instructions):
        self._next_step()
        return self.client.analyze_image(image_bytes, instructions)


class _CombinedEvents:
    """Events from several files, so validation knows about all of them."""

    def __init__(self, paths):
        self.paths = paths

    def get_all_events(self):
        events = []
        for path in self.paths:
            events.extend(EventRepository(path).get_all_events())
        return events


class AppController:

    def __init__(self, config, events_file=DEFAULT_EVENTS_FILE, store=None,
                 ai_factory=create_ai_client):
        self.config = config
        self.default_events_file = Path(events_file)
        self.events_file = self.default_events_file
        self.store = store or DatasetStore.from_config(config)
        self.ai_factory = ai_factory
        self.prompt_builder = PromptBuilder()
        self.event_manager = EventManager(EventRepository(events_file))
        self._ai_client = None

    # --- Events ------------------------------------------------------------

    def load_events(self, path=None):
        """Load an events file and return one EventRow per record.

        If loading fails, the previously loaded file stays in use.
        """
        path = Path(path or self.events_file)
        manager = EventManager(EventRepository(path))

        try:
            events = manager.get_events()
        except FileNotFoundError:
            raise EventLoadError(f"Events file not found: {path}")
        except (OSError, ValueError) as error:
            raise EventLoadError(f"Could not read {path.name}: {error}")

        if not isinstance(events, list):
            raise EventLoadError(
                f"{path.name} must contain a list of events"
            )

        self.events_file = path
        self.event_manager = manager

        rows = []
        seen = []
        for event in events:
            if not isinstance(event, dict):
                rows.append(EventRow(
                    {"name": "Invalid record"},
                    ["This record is not an event"],
                    False,
                ))
                continue

            errors = manager.get_validation_errors(event)
            event_id = event.get("event_id")
            if event_id not in (None, "") and event_id in seen:
                errors.append(f"Another event already uses ID {event_id}")
            seen.append(event_id)
            rows.append(EventRow(event, errors, manager.has_context(event)))

        return rows

    def generation_problem(self, row, group):
        """Return why this event can't be used with this group, or None."""
        if row is None:
            return "Select an event to begin."
        if row.errors:
            return "This event can't be used: " + "; ".join(row.errors)
        if group in ("B", "C") and not row.has_context:
            return f"Group {group} needs an event with contextual information."
        return None

    # --- Generation and validation (slow: run these in the background) ------

    def generate(self, event, group, report):
        """Generate and store an image; return its dataset record.

        report(message, steps_done, steps_total) is called as work proceeds.
        """
        steps = GENERATION_STEPS[group]
        report("Connecting to the AI service...", 0, len(steps))

        # Find out now if the result couldn't be saved, before any AI calls.
        self.store.get_records()

        if self._ai_client is None:
            self._ai_client = self.ai_factory(self.config)

        generator = GeneratorFactory.create_generator(
            group,
            self.prompt_builder,
            StatusAIClient(self._ai_client, steps, report),
        )
        result = generator.generate(event)

        report("Saving to the dataset...", len(steps), len(steps))
        return self.store.save(result, event)

    def validate(self, fix=False):
        paths = [self.default_events_file]
        if self.events_file != self.default_events_file:
            paths.append(self.events_file)

        validator = DatasetValidator(self.store, _CombinedEvents(paths))
        return validator.validate(fix=fix)


def describe_error(error):
    """Log an error and return a message that helps the user fix it."""
    if isinstance(error, AIServiceError):
        logger.error("%s", error)
        return (
            f"The AI service could not complete the request. {error}\n"
            "Check your internet connection and API key, then try "
            "again. Saved images can still be browsed and validated. "
            "Details are in logs/errors.log."
        )

    if isinstance(error, (ConfigError, DatasetError, ValueError)):
        logger.error("%s", error)
        return str(error)

    logger.error("Unexpected error: %s", error, exc_info=error)
    return f"Something went wrong: {error}\nDetails are in logs/errors.log."
