import json
from pathlib import Path
from datetime import datetime
from math import radians, sin, cos, asin, sqrt


from jsonschema import validate, FormatChecker

def load_events():
    project_folder = Path(__file__).parent.parent
    events_path = project_folder / "data" / "events.json"

    with open(events_path, "r", encoding="utf-8") as file:
        return json.load(file)

def test_events_json_exists_and_contains_events():
    project_folder = Path(__file__).parent.parent
    events_path = project_folder / "data" / "events.json"

    assert events_path.exists(), "events.json file does not exist"

    with open(events_path, "r", encoding="utf-8") as file:
        data = json.load(file)


    assert isinstance(data, dict)
    assert "events" in data
    assert isinstance(data["events"], list)
    assert len(data["events"]) > 0

def test_event_ids_are_unique():
    project_folder = Path(__file__).parent.parent
    events_path = project_folder / "data" / "events.json"

    with open(events_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    event_ids = [event["id"] for event in data["events"]]
    assert len(event_ids) == len(set(event_ids)), "Duplicate event IDs found"

def test_events_have_required_fields():
    project_folder = Path(__file__).parent.parent
    events_path = project_folder / "data" / "events.json"

    with open(events_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    required_fields = {
        "id",
        "source",
        "source_id",
        "source_url",
        "title",
        "description",
        "category",
        "start",
        "end",
        "all_day",
        "venue_name",
        "address",
        "latitude",
        "longitude",
        "price_min_chf",
        "price_max_chf",
        "ticket_url",
        "language",
        "image_url",
        "last_seen_at"
    }

    for event in data["events"]:
        missing_fields = required_fields - event.keys()

        assert not missing_fields, (
            f"Event {event.get('id')} is missing fields: {missing_fields}"
        )
#Test4 = Data types are correct
def test_event_data_types():
    project_folder = Path(__file__).parent.parent
    events_path = project_folder / "data" / "events.json"

    with open(events_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    for event in data["events"]:
        assert isinstance(event["id"], str)
        assert isinstance(event["title"], str)
        assert isinstance(event["category"], str)
        assert isinstance(event["all_day"], bool)
        assert isinstance(event["latitude"], (int, float))
        assert not isinstance(event["latitude"], bool)
        assert isinstance(event["longitude"], (int, float))
        assert not isinstance(event["longitude"], bool)

# Test 5 Dates are Valid
def test_event_dates_are_valid():
    project_folder = Path(__file__).parent.parent
    events_path = project_folder / "data" / "events.json"

    with open(events_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    for event in data["events"]:
        start = datetime.fromisoformat(
            event["start"].replace("Z", "+00:00")
        )
        end = datetime.fromisoformat(
            event["end"].replace("Z", "+00:00")
        )
        assert start is not None
        assert end is not None

# Test 6 End date is not before start date
def test_event_end_is_not_before_start():
    data = load_events()

    for event in data["events"]:
        start = datetime.fromisoformat(
            event["start"].replace("Z", "+00:00")
        )
        end = datetime.fromisoformat(
            event["end"].replace("Z", "+00:00")
        )
        assert end >= start, (
            f"event {event['id']} ends before it starts"
        )
# Test 7: Categories are valid
def test_event_categories_are_valid():
    data = load_events()

    allowed_categories = {
        "nightlife_music",
        "sports",
        "culture",
        "talks_university",
        "food_drinks",
        "other"
    }

    for event in data["events"]:
        assert event["category"] in allowed_categories, (
            f"Invalid category in event {event['id']}"
        )

# Test 8:Coordinates are valid and within
def test_event_coordinates_are_valid_and_within_radius():
    data = load_events()

    st_gallen_lat = 47.4245
    st_gallen_lng = 9.3767
    radius_km = 15

    for event in data["events"]:
        lat = event["latitude"]
        lng = event["longitude"]

        assert -90 <= lat <= 90
        assert -180 <= lng <= 180

        lat1 = radians(st_gallen_lat)
        lng1 = radians(st_gallen_lng)
        lat2 = radians(lat)
        lng2 = radians(lng)

        dlat = lat2 - lat1
        dlng = lng2 - lng1
        a =(
            sin(dlat /2) ** 2
            + cos(lat1) * cos(lat2) * sin(dlng /2) ** 2
        )
        distance = 6371 * 2 * asin(sqrt(a))

        assert distance <= radius_km, (
            f"Event {event['id']} is outside the 15 km radius"
        )

#Test 9 JSON SCHEMA
def test_events_match_json_schema():
    project_folder = Path(__file__).parent.parent
    schema_path = project_folder / "event_schema.json"

    data = load_events()

    with open(schema_path, "r", encoding="utf-8") as file:
        schema = json.load(file)


    validate(
        instance=data,
        schema=schema,
        format_checker=FormatChecker()
    )
