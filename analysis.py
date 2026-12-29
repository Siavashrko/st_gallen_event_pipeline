import json
from jsonschema import validate, FormatChecker, ValidationError
from importlib.metadata import distribution
import re
import logging
import pandas as pd
import numpy as np
from pathlib import Path
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from config import load_config



def process_data():
    #Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("pipeline.log", encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
    logger = logging.getLogger(__name__)
    logger.info("Starting Eventfrog analysis")

    input_path = Path(__file__).parent / "data" / "events_raw.json"


    #Load saved API data
    with open(input_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    events = data["events"]
    location_cache = data["locations"]
    print("\n--- First event from eventfrog ---")
    events_without_location = [
        event for event in events
        if not event.get("locationIds")
    ]

    print("\n--- EVENTS WITHOUT LOCATION IDS ---")
    print("Total:", len(events_without_location))

    for event in events_without_location[:5]:
        print("\nTitle:", event.get("title"))
        print("Location IDs:", event.get("locationIds"))
        print("Location alias:", event.get("locationAlias"))

    def get_alias(alias):
        if isinstance(alias, dict):
            return ( alias.get("de") or alias.get("en") or alias.get("fr") or "" )

        return alias or ""
    events_with_alias = [ event for event in events_without_location if
        get_alias(event.get("locationAlias")).strip() ]

    print("\n--- First 10 Events without location information ---")
    events_without_alias = [ event for event in events_without_location
        if not get_alias(event.get("locationAlias")).strip() ]

    print("\n--- LOCATION ALIAS SUMMARY ---")
    print("Events with location alias:", len(events_with_alias))
    print("Events without location alias:", len(events_without_alias))
    print("\n--- FIRST 10 EVENTS WITHOUT ANY LOCATION ---")

    events_df = pd.DataFrame(events)

    locations_df = pd.DataFrame.from_dict(
        location_cache,
        orient="index"
    )
    events_df = events_df.explode("locationIds")

    events_df["locationIds"] = events_df["locationIds"].astype(str)
    locations_df["id"] = locations_df["id"].astype(str)

    print("Event location IDs:", events_df["locationIds"].head(10).tolist())

    merged_df = events_df.merge(
        locations_df,
        left_on="locationIds",
        right_on="id",
        how="left",
        suffixes=("_event", "_location")
    )

    print("\n--- MERGE DIAGNOSTICS ---")
    print("Events before merge:", len(events_df))
    print("Rows after merge:", len(merged_df))
    print("Rows with coordinates:", merged_df[["lat", "lng"]].notna().all(axis=1).sum())
    print("Rows without coordinates:", merged_df[["lat", "lng"]].isna().any(axis=1).sum())

    def clean_title(title):
        if isinstance(title, dict):
            return title.get("en") or title.get("de") or title.get("fr")

        return title
    merged_df["event_title"] = merged_df["title_event"].apply(clean_title)

    print(merged_df[["event_title", "city", "lat", "lng"]].isna().sum())
    merged_df = merged_df.dropna(subset=["lat", "lng"])


    print("Merged rows:", len(merged_df))
    print("Column:", merged_df.columns.tolist())
    print(merged_df[["begin"]].head(10))

    geo_df = merged_df.dropna(subset=["lat", "lng"]).copy()
    print("event with cordinates:", len(geo_df))
    geo_df["begin"]  = pd.to_datetime(geo_df["begin"], errors="coerce", utc=True)



    now = pd.Timestamp.now(tz="UTC")
    end_date = now + pd.Timedelta(days=30)


    print("Original begin values:")



    geo_df["end"] = pd.to_datetime(
        geo_df["end"], errors="coerce", utc=True
    )

    geo_df["end"] = geo_df["end"].fillna(geo_df["begin"])

    print("\n--- DATE DIAGNOSTICS ---")
    print("Events before date filter:", len(geo_df))
    print("Current UTC time:", now)
    print("30-day deadline:", end_date)
    print("Earliest event:", geo_df["begin"].min())
    print("Latest event:", geo_df["begin"].max())

    geo_df = geo_df[
        (geo_df["begin"] <= end_date) &
        (geo_df["begin"] >= now)
    ].copy()
    print(" Event after data filter:", len(geo_df))

    settings = load_config()

    st_gallen_lat = settings["location"]["latitude"]
    st_gallen_lng = settings["location"]["longitude"]
    radius_km = settings["location"]["radius_km"]

    lat1 = np.radians(geo_df["lat"].astype(float))

    lng1 = np.radians(geo_df["lng"].astype(float))

    lat2 = np.radians(st_gallen_lat)

    lng2 = np.radians(st_gallen_lng)

    dlat = lat1 - lat2

    dlng = lng1 - lng2

    a = (

        np.sin(dlat / 2) ** 2

        + np.cos(lat1) * np.cos(lat2) * np.sin(dlng / 2) ** 2

    )



    geo_df["distance_km"] = 6371 * 2 * np.arcsin(np.sqrt(a))
    geo_df = geo_df[geo_df["distance_km"] <= radius_km].copy()

    print("\n--- DISTANCE DIAGNOSTICS ---")
    print("Events before distance filter:", len(geo_df))
    print("Minimum distance:", geo_df["distance_km"].min())
    print("Maximum distance:", geo_df["distance_km"].max())
    print(f"Events within {radius_km} km:", len(geo_df))

    geo_df = geo_df.sort_values("distance_km")



    required_columns = [
        "event_title",
        "begin",
        "end",
        "city",
        "lat",
        "lng",
        "distance_km"
    ]

    print("\n--- Missing values ---")
    print(geo_df[required_columns].isna().sum())
    #2. Check invalid dates#
    print("\n--- Invalid dates ---")
    print("Invalid begin dates:", geo_df["begin"].isna().sum())
    print("Invalid end dates:", geo_df["end"].isna().sum())
    #3. Check coordinates and distance#
    print("\n--- Geographic validation ---")
    print("Latitude range:", geo_df["lat"].min(), "-", geo_df["lat"].max())
    print("Longitude range:", geo_df["lng"].min(), "-", geo_df["lng"].max())
    print("Maximum distance:", geo_df["distance_km"].max())
    #4. Check duplicate events#
    print("\n--- Duplicate events ---")
    print("Duplicate event IDs:", geo_df["id_event"].duplicated().sum())
    #5. Display event details#
    print("\n--- Validated events ---")
    print( geo_df[ ["id_event", "event_title", "begin", "end", "city", "distance_km"] ].head(10).to_string(index=False) )

    geo_df["city"] = (
        geo_df["city"]
        .str.strip()
        .replace({"ST.Gallen": "St. Gallen"})
    )
    def get_german_description(description):
        if isinstance(description, dict):
            return (
                    description.get("de")
                    or description.get("fr")
                    or description.get("en")
                    or ""
            )
        if isinstance(description, str):
            return description
        return ""

    def classify_event(title, description):
        text = f"{title or ''} {description or ''}".lower()

        text = BeautifulSoup(text, "html.parser").get_text(" ")


        categories = {
            "nightlife_music": [
                "konzert", "musik", "musikveranstaltung",
                "party", "nachtleben", "club", "dj",
                "festival", "karaoke", "tanz", "tanzen",
                "disco", "live-musik", "live musik",
                "abendunterhaltung", "volksfest",
                "chilbi", "fasnacht", "stadtfest",
                "dorffest", "jazz", "gesang",
                "chor", "singen", "openair",
                "open air", "nachtclub", "band",
                "show", "live performance",
                "concert", "nightlife", "dance"
            ],

            "sports": [
                "sport", "sportveranstaltung",
                "fussball", "fußball", "eishockey",
                "hockey", "tennis", "basketball",
                "volleyball", "handball", "radfahren",
                "radsport", "velofahren", "velorennen",
                "laufen", "lauf", "marathon",
                "fitness", "cycling", "indoor cycling",
                "eisstockschiessen", "eisstockschießen",
                "turnier", "wettkampf", "meisterschaft",
                "schwimmen", "kampfsport", "bjj",
                "schwingen", "hornussen", "turnfest",
                "yoga", "wandern", "klettern",
                "football", "soccer", "running",
                "swimming", "tournament", "competition"
            ],

            "culture": ["rohmaterial",
                "kunstschaffende",
                "grafiken",
                "grafik",
                "fotografien",
                "fotos",
                "werke",
                "zeichnungen",
                "videoarbeiten",
                "bildende kunst",
                "kunstprojekt",
                "ausstellungsraum",
                "zündholzfabrik",
                "farbintensive werke",
                "adventskalender",
                "atelier",
                "kunst", "kunsthaus", "kunstsammlung",
                "kunstmuseum", "kunstschaffende",
                "kunstausstellung", "ausstellung",
                "sonderausstellung", "adventsausstellung",
                "museum", "galerie", "vernissage",
                "theater", "kino", "film", "kultur",
                "fotografie", "skulptur", "literatur",
                "lesung", "buch", "geschichte",
                "handwerk", "design", "krippen",
                "videoarbeiten", "kunstwerke",
                "zeichnungen", "drucke", "textile arbeiten",
                "adventskalender", "weihnachtsgeschichte",
                "materialien", "traditionen",
                "bildende kunst", "künstler",
                "künstlerin", "kunstprojekt",
                "art", "exhibition", "gallery",
                "cinema", "photography", "literature",
                "theatre", "museum"
            ],

            "talks_university": [
                "vortrag", "universität", "universitaet",
                "hochschule", "seminar", "konferenz",
                "diskussion", "podium", "referat",
                "wissenschaft", "workshop", "tagung",
                "symposium", "gespräch", "informationstag",
                "weiterbildung", "kurs", "bildung",
                "forschung", "lehrgang", "zertifikat",
                "ausbildung", "fortbildung",
                "sprachkurs", "sprachniveau",
                "anfänger", "anfängerinnen",
                "niveau", "sprachunterricht",
                "englisch", "dänisch", "italienisch",
                "manosphere", "masculinities",
                "gesellschaft", "politik",
                "frauenrevolution", "errungenschaften",
                "lecture", "university", "conference",
                "discussion", "research", "education"
            ],

            "food_drinks": [
                "essen", "restaurant", "wein", "bier",
                "verkostung", "weinprobe", "degustation",
                "kochen", "kulinarisch", "genuss",
                "brunch", "abendessen", "frühstück",
                "mittagessen", "street food", "kaffee",
                "schokolade", "metzgete", "raclette",
                "fondue", "buurezmorge", "bauernmarkt",
                "lebensmittel", "getränke", "apéro",
                "aperitif", "cocktail", "bar",
                "food", "wine tasting", "beer tasting",
                "cooking", "dinner", "tasting",
                "food market"
            ]

        }
        for category, keywords in categories.items():
            for keyword in keywords:

                pattern = r"(?<!\w)" + re.escape(keyword)
                if re.search(pattern, text):
                    return category

        return "other"
    geo_df["description_de"] = geo_df["shortDescription"].apply(
        get_german_description
    )

    geo_df["category"] = geo_df.apply(
        lambda row: classify_event(
            row["event_title"],
            row["description_de"]
        ),
        axis=1
    )

    print("\n --- Category distribution ---")
    print(geo_df["category"].value_counts())


    test_events = [
        ("Indoor Cycling", ""),
        ("Karaoke!", ""),
        ("City Eisstockschiessen 2026", ""),
        ("Adventsausstellung", "")
    ]

    for title, description in test_events:
        print(title, "→", classify_event(title, description))

    print(
        geo_df[["event_title", "shortDescription"]]
        .head(28)
        .to_string(index=False)
    )
    other_events = geo_df[geo_df["category"] == "other"]


    allowed_categories = {
        "nightlife_music",
        "sports",
        "culture",
        "talks_university",
        "food_drinks",
        "other"
    }

    invalid_categories = geo_df[
        ~geo_df["category"].isin(allowed_categories)
    ]

    print("Invalid categories:", len(invalid_categories))
    print("Category distribution:")
    print(geo_df["category"].value_counts())

    def clean_event(event):
        cleaned_event = {}

        for key, value in event.items():
            if value is None:
                cleaned_event[key] = None
            elif isinstance(value, (dict, list)):
                cleaned_event[key] = value
            elif pd.isna(value):
                cleaned_event[key] = None
            else:
                cleaned_event[key] = value

        return cleaned_event

    print("example image data:", geo_df["img"].dropna().head(3).tolist())

    def get_venue_name(value):
        if isinstance(value, dict):
            return (value.get("de") or value.get("en") or
                    value.get("fr") or "")
        if isinstance(value, str):
            return value
        return ""

    def convert_event(row):
        return {"id": f"eventfrog_{row['id_event']}", "source": "eventfrog", "source_id": str(row["id_event"]),
                "source_url": row["url_event"], "title": row["event_title"], "description": row["description_de"],
                "category": row["category"], "start": row["begin"].isoformat(), "end": row["end"].isoformat(),
                "all_day": False, "venue_name": get_venue_name(row["title_location"]), "address": row["addressLine"],
                "latitude": float(row["lat"]), "longitude": float(row["lng"]), "price_min_chf": row["lowestTicketPrice"],
                "price_max_chf": None, "ticket_url": row["presaleLink"], "language": None,
                "image_url":
                    row["img"].get("url")
                    if isinstance(row["img"], dict)
                    else row["img"] if isinstance(row["img"], str)
                    else None,
                "last_seen_at": datetime.now(timezone.utc).isoformat()}
    print("\n--- BEFORE DEDUPLICATION ---")
    print("Total rows:", len(geo_df))
    print("Unique event IDs:", geo_df["id_event"].nunique())
    print("Duplicate rows:", geo_df["id_event"].duplicated().sum())

    geo_df = geo_df.drop_duplicates(
        subset="id_event",
        keep="first"
    ).copy()

    print("\n--- AFTER DEDUPLICATION ---")
    print("Total rows:", len(geo_df))
    print("Unique event IDs:", geo_df["id_event"].nunique())
    print("Duplicate rows:", geo_df["id_event"].duplicated().sum())

    final_events = [
        clean_event(convert_event(row))
        for _, row in geo_df.iterrows()
    ]
    print("total converted events:", len(final_events))

    ids = [event["id"] for event in final_events]

    print("\n--- FINAL DUPLICATE CHECK ---")
    print("Total events:", len(ids))
    print("Unique IDs:", len(set(ids)))
    print("Duplicate IDs:", len(ids) - len(set(ids)))




    # Create_the_final_output_structure
    output_data = { "generated_at": datetime.now(timezone.utc).isoformat(), "events": final_events }
    print("Total events:", len(output_data["events"]))
    print("Generated at:", output_data["generated_at"])


    output_path = Path(__file__).parent / "data" / "events.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            output_data,
            file,
            ensure_ascii=False,
            indent=4,
            allow_nan=False
        )
    print("JSON saved successfully:", output_path)
    logger.info("Event JSON saved successfully")
    logger.info("Total events generated: %s", len(final_events))

    # Validate generated events.json against event_schema.json
    base_path = Path(__file__).parent
    events_path = base_path / "data" / "events.json"
    schema_path = base_path / "event_schema.json"

    with open(events_path, "r", encoding="utf-8") as file:
        events_data = json.load(file)

    with open(schema_path, "r", encoding="utf-8") as file:
        event_schema = json.load(file)

    try:
        validate(
            instance=events_data,
            schema=event_schema,
            format_checker=FormatChecker()
        )
        print("Json schema validation: PASSED")

    except ValidationError as error:
        logger.exception("JSON schema validation failed")
        print(" JSON schema validation: failed")
        print("Reason", error.message)
        raise

    logger.info("JSON schema validation passed")



    with open (output_path, "r", encoding="utf-8") as file:
        saved_data = json.load(file)
    print("\n---Json validation---")

    print("valid JSON:", isinstance(saved_data, dict))
    print("Total events:", len(saved_data["events"]))

    event_ids = [event["id"] for event in saved_data["events"]]

    print("Duplicate IDs:",
          len(event_ids) - len(set(event_ids))
    )
    required_fields ={
        "id", "source", "source_id", "source_url", "title", "description", "category", "start", "end", "all_day",
        "venue_name", "address", "latitude", "longitude", "price_min_chf", "price_max_chf", "ticket_url", "language",
        "image_url", "last_seen_at"
    }
    for index, event in enumerate(saved_data["events"]):
        missing = required_fields - event.keys()

        if missing:
            print(f"Event {index} missing fields:", missing)
    print(" JSON validation completed.")




    print("\n--- Data Validation ---")

    for index, event in enumerate(saved_data["events"]):

        try:
            start = pd.to_datetime(event["start"], utc=True)
            end = pd.to_datetime(event["end"], utc=True)

            if end < start:
                print(f"Event {index:} End date is before start date")
        except (ValueError, TypeError):
            print(f"Event {index}: Invalid date format")



        if not isinstance(event["title"], str):
            print(f"Event {index}: Invalid title type")

        if not isinstance(event["latitude"], (int, float)):
            print(f"Event {index}: Invalid latitude type")

        if not isinstance(event["longitude"], (int, float)):
            print(f"Event {index}: Invalid longitude type")

        if not isinstance(event["all_day"], bool):
            print(f"Event {index}: Invalid all_day type")

    print("Data Validation cmplete")
    print("\n--- Essential field validation")

    essential_fields = [
        "title",
        "start",
        "end",
        "category",
        "venue_name",
        "latitude",
        "longitude"
    ]
    for index, event in enumerate(saved_data["events"]):
        for field in essential_fields:
            if event[field] is None or event[field] == "":
                print(f"Event {index}: Missing {field}")
    print("Essential field validation completed.")

if __name__ == "__main__":
    process_data()
