
import json
from data_access import EventRepository


def create_test_events(tmp_path):
    events = [
        {
            "event_id": 1,
            "name": "Tornado",
            "description": "A tornado event",
            "location": "Oklahoma",
            "weather": "Stormy",
            "time": "Afternoon"
        },
        {
            "event_id": 2,
            "name": "Flood",
            "description": "A flood event",
            "location": "Texas",
            "weather": "Rainy",
            "time": "Morning"
        }
    ]

    file_path = tmp_path / "events.json"
    file_path.write_text(json.dumps(events))
    return file_path


def test_get_all_events(tmp_path):
    file_path = create_test_events(tmp_path)
    repository = EventRepository(file_path)

    events = repository.get_all_events()

    assert len(events) == 2
    assert events[0]["name"] == "Tornado"


def test_get_event_by_id(tmp_path):
    file_path = create_test_events(tmp_path)
    repository = EventRepository(file_path)

    event = repository.get_event(1)

    assert event is not None
    assert event["name"] == "Tornado"


def test_get_nonexistent_event(tmp_path):
    file_path = create_test_events(tmp_path)
    repository = EventRepository(file_path)

    event = repository.get_event(99)

    assert event is None
