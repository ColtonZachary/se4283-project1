from datetime import datetime


class EventManager:

    REQUIRED_FIELDS = [
        "event_id",
        "name",
        "description",
        "location",
        "date",
        "time"
    ]

    DATE_FORMAT = "%Y-%m-%d"

    def __init__(self, repository):
        self.repository = repository

    def get_events(self):
        return self.repository.get_all_events()

    def get_event(self, event_id):
        event = self.repository.get_event(event_id)

        if event is None:
            raise ValueError("Event not found")

        return event

    def get_validation_errors(self, event):
        """Return a list of human-readable problems with an event record."""
        errors = []

        for field in self.REQUIRED_FIELDS:
            if field not in event or not event[field]:
                errors.append(f"Missing required field: {field}")

        date = event.get("date")
        if date:
            try:
                datetime.strptime(date, self.DATE_FORMAT)
            except (TypeError, ValueError):
                errors.append(
                    f"Invalid date '{date}': expected format YYYY-MM-DD"
                )

        context = event.get("context")
        if context is not None and not isinstance(context, dict):
            errors.append("Field 'context' must be an object of key/value pairs")

        return errors

    def validate_event(self, event):
        return not self.get_validation_errors(event)

    def has_context(self, event):
        """Groups B and C need verified contextual information."""
        context = event.get("context")
        return isinstance(context, dict) and any(context.values())
