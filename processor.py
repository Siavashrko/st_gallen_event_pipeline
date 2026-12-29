import json
from pathlib import Path
from eventfrog import fetch_location

file_path = Path(__file__).parent / "data" / "events.json"
output_path = Path(__file__).parent/"data" / "events_raw.json"
print(file_path)

with open(file_path, "r", encoding="utf-8") as file:
    events = json.load(file)


all_location_ids = []
for event in events:
    location_ids = event.get("locationIds", [])
    all_location_ids.extend(location_ids)

unique_location_ids = sorted(set(all_location_ids))
print("Total location ID:", len(all_location_ids))
print("Total Unique ID:", len(unique_location_ids))

location_cache = {}
for location_id in unique_location_ids:
    try:
        location_response = fetch_location(location_id)
        locations = location_response["locations"]

        if locations:
            location_cache[location_id] = locations[0]

    except Exception as error:
        print(f"failed {location_id}: {error}")
print("\n--- Cache summary---")
print("successfully cached:", len(location_cache))


all_location_ids = []
import json
import pandas as pd
from html.parser import locatestarttagend_tolerant
from pathlib import Path
from eventfrog import fetch_location

file_path = Path(__file__).parent / "data" / "events.json"
print(file_path)

with open(file_path, "r", encoding="utf-8") as file:
    events = json.load(file)

all_location_ids = []
for event in events:
    location_ids = event.get("locationIds", [])
    all_location_ids.extend(location_ids)

    unique_location_ids = sorted(set(all_location_ids))
    print("Total location ID:", len(all_location_ids))
    print("Total Unique ID:", len(unique_location_ids))

location_cache = {}
for location_id in unique_location_ids:
    try:
        location_response = fetch_location(location_id)
        if location_response is None:
            print(f"skipping location: {location_id}")
            continue

        locations = location_response.get("locations", [])

        if locations:
            location_cache[str(location_id)] = locations[0]
            print(f"Successfully fetched:{location_id}")
        else:
            print(f"No location found:{location_id}")
    except Exception as error:
        print(f"failed {location_id}: {error}")
        continue

print("\n--- Cache summary---")
print("successfully cached:", len(location_cache))


all_location_ids = []
for event in events:
    print(event.keys())

    print("Event ID:", event["id"])
    print("Title:", event["title"])
    print("Start:", event["begin"])
    print("End:", event["end"])
    print("URL:", event["url"])
    location_ids = event["locationIds"]

    ## extract the location ID

    print("Location IDs:", location_ids)
    ## Fetch location information from Eventfrog API
    failed_location_ids = []
    location_response = fetch_location(location_id)

    if not location_response:
        failed_location_ids.append(location_id)
        continue

    locations = location_response.get("locations", [])

    if not locations:
        failed_location_ids.append(location_id)
        continue

    location = locations[0]
    location_cache[str(location_id)] = location


    ## Extract and display venue information
    if locations:
        location = locations[0]
        print("\n--- Location Information ---")
        print("Venue:", location.get("title", "Not available"))
        print("Address:", location.get("addressLine", "Not available"))
        print("Postal code:", location.get("zip", "Not available"))
        print("City:", location.get("city", "Not available"))
        print("Country:", location.get("country", "Not available"))
        print("Latitude:", location.get("lat", "Not available"))
        print("Longitude:", location.get("lng", "Not available"))
    else:
            print("No loc info available")
with open(output_path, "w", encoding="utf-8") as file:
    json.dump(
        {
            "events": events,
            "locations": location_cache
        },
        file,
        ensure_ascii=False,
        indent=4
    )

print("Data saved to:", output_path)
print("Data successfully saved!")











