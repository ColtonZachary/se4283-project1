class EventManager:

    def __init__(self, repository):
        self.repository = repository

    def get_events(self):
        return self.repository.get_all_events()

    def get_event(self, event_id):
        event = self.repository.get_event(event_id)

        if event is None:
            raise ValueError("Event not found")

        return event

    def validate_event(self, event):
        required_fields = [
            "event_id",
            "name",
            "description",
            "location",
            "weather",
            "time"
        ]

        for field in required_fields:
            if field not in event or not event[field]:
                return False

        return True