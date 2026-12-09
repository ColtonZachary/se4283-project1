import json

class EventRepository:

    def __init__(self, file_path):
        self.file_path = file_path

    def get_all_events(self):
        with open(self.file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def get_event(self, event_id):
        events = self.get_all_events()

        for event in events:
            if event["event_id"] == event_id:
                return event

        return None