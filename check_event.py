import json
from datetime import datetime, timezone
from pathlib import Path

file_path = Path(__file__).parent/ "data"/"events_raw.json"
with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

now = datetime.now(timezone.utc)

future_events = []

for event in future_events:
    begin = event.get("begin")

    if begin:
        event_data = datetime.fromisoformat(
            begin.replace("Z", "+00:00")
        )

        if event_date >= now:
            future_events.append(event)

print("Total row:", len(data["events"]))
print("upcoming events",len(future_events))