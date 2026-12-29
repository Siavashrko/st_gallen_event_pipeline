import requests
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from dotenv import load_dotenv


# —————————————————
# 1. CONFIGURATION
# —————————————————

BASE_DIR = Path(__file__).parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("EVENTFROG_API_KEY")

API_URL = "https://api.eventfrog.net/public/v1/events"
LOCATION_API_URL = "https://api.eventfrog.net/public/v1/locations"

DATA_DIR = BASE_DIR / "data"
RAW_DATA_PATH = DATA_DIR / "events_raw.json"


# —————————————————
# 2. FETCH EVENTS
# —————————————————


def fetch_events():

    if not API_KEY:
        raise RuntimeError("EVENTFROG_API_KEY is missing from .env")

    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }

    today = datetime.now(timezone.utc).date()
    end_date = today + timedelta(days=30)

    per_page = 1000
    page = 1

    all_events = []
    total_resources = None

    try:

        while True:

            params = {
                "from": today.isoformat(),
                "to": end_date.isoformat(),
                "lat": 47.4245,
                "lng": 9.3767,
                "r": 15,
                "page": page,
                "perPage": per_page
            }

            print(f"\nRequesting page {page}...")

            response = requests.get(
                API_URL,
                headers=headers,
                params=params,
                timeout=30
            )

            print("Request URL:", response.url)
            print("Response status:", response.status_code)

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise RuntimeError(
                    "Eventfrog returned an unexpected response format"
                )

            events = data.get("events", [])

            if not isinstance(events, list):
                raise RuntimeError(
                    "Eventfrog returned an invalid events format"
                )

            if total_resources is None:
                total_resources = data.get("totalNumberOfResources")

            print("Events retrieved on this page:", len(events))

            if events:
                print("First event:", events[0].get("begin"))
                print("Last event:", events[-1].get("begin"))

            if not events:
                print("No more events. Pagination finished.")
                break

            all_events.extend(events)

            print("Total events collected so far:", len(all_events))

            if len(events) < per_page:
                print("Last page reached.")
                break

            page += 1

        print("\n--- PAGINATION SUMMARY ---")
        print("Total resources reported:", total_resources)
        print("Total events collected:", len(all_events))
        print("Pages requested:", page)

        return {
            "totalNumberOfResources": total_resources,
            "events": all_events
        }

    except requests.RequestException as error:

        if error.response is not None:
            print("API error response:", error.response.text[:1000])

        raise RuntimeError(
            f"Eventfrog API request failed on page {page}: {error}"
        ) from error

    except ValueError as error:
        raise RuntimeError(
            f"Eventfrog returned invalid JSON on page {page}"
        ) from error


# —————————————————
# 3. FETCH LOCATIONS IN BATCHES
# —————————————————

def fetch_locations(location_ids):

    if not API_KEY:
        raise RuntimeError("EVENTFROG_API_KEY is missing from .env")

    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }

    all_locations = []

    batch_size = 100

    total_batches = (
        len(location_ids) + batch_size - 1
    ) // batch_size

    for i in range(0, len(location_ids), batch_size):

        batch = location_ids[i:i + batch_size]

        batch_number = (i // batch_size) + 1

        # Send multiple IDs using repeated query parameters.
        params = [
            ("id", location_id)
            for location_id in batch
        ]

        print(
            f"Fetching location batch" 
            f"{batch_number}/{total_batches} "
            f"({len(batch)} IDs)"
        )

        try:
            response = requests.get(
                LOCATION_API_URL,
                headers=headers,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            data = response.json()

            locations = data.get("locations", [])

            all_locations.extend(locations)

        except requests.RequestException as error:
            raise RuntimeError(
                f"Location batch {batch_number} failed: {error}"
            ) from error

        except ValueError as error:
            raise RuntimeError(
                f"Invalid JSON in location batch {batch_number}"
            ) from error

    return all_locations


# —————————————————
# 4. SAVE RAW DATA
# —————————————————

def save_raw_data(events, location_cache):

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    raw_data = {
        "events": events,
        "locations": location_cache
    }

    with open(
        RAW_DATA_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            raw_data,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nRaw data saved to: {RAW_DATA_PATH}")


# —————————————————
# 5. MAIN PIPELINE
# —————————————————

def main():

    print("Starting Eventfrog data extraction...\n")

    # Fetch events
    events_data = fetch_events()

    events = events_data.get("events", [])

    print(f"Total events retrieved: {len(events)}")

    # Collect location IDs
    all_location_ids = []

    for event in events:

        location_ids = event.get("locationIds", [])

        all_location_ids.extend(location_ids)

    # Remove duplicates
    unique_location_ids = sorted(
        set(str(location_id) for location_id in all_location_ids)
    )

    print(
        f"Unique location IDs: {len(unique_location_ids)}"
    )

    # Fetch locations in batches
    locations = fetch_locations(unique_location_ids)

    # Build location cache
    location_cache = {}
    for location in locations:
        location_id = location.get("id")
        if location_id is not None:
            location_cache[str(location_id)] = location
    # Report results
    print("\n— EXTRACTION SUMMARY —")
    print(f"Events retrieved: {len(events)}")
    print(
        f"Unique location IDs requested: "
    f"{len(unique_location_ids)}"
    )
    print(
        f"Locations successfully retrieved: " 
        f"{len(location_cache)}"
    )
    print(
        f"Locations missing: "
    f"{len(unique_location_ids) - len(location_cache)}"
    )
    # Save everything
    save_raw_data(events, location_cache)
    print("\nEventfrog extraction completed!")
    # —————————————————
    # 6. EXECUTION
    # —————————————————
if __name__ == "__main__":
    main()
raw_path = Path(__file__).parent / "data" / "events_raw.json"

with open(raw_path, "r", encoding="utf-8") as file:
    data = json.load(file)

print("Raw events:", len(data["events"]))
print("Raw events:", len(data["locations"]))


