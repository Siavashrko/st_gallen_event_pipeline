# St. Gallen Event Pipeline

A Python data pipeline that collects events from the Eventfrog Public API, processes the data, and saves structured events to JSON.

The project focuses on events within 15 km of St. Gallen over the next 30 days.

## Project Overview

The pipeline collects event information, connects events with their locations, filters the results, assigns categories, removes duplicate IDs, and validates the final output.

## How It Works

```text
Eventfrog API
      |
      v
Fetch events using pagination
      |
      v
Fetch location details in batches
      |
      v
Save data/events_raw.json
      |
      v
Clean and process data with Pandas
      |
      v
Filter by date and distance
      |
      v
Categorize events
      |
      v
Remove duplicate IDs
      |
      v
Save data/events.json
      |
      v
Validate JSON Schema
```

## Features

- Eventfrog API integration
- Pagination for retrieving multiple pages of events
- Batch requests for location information
- Date and distance filtering
- Automatic event categorization
- Duplicate ID removal
- JSON output and schema validation
- Automated tests with pytest
- Local browser preview
- GitHub Actions workflow for scheduled execution

## Technologies

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Requests | API requests |
| Pandas | Data processing |
| NumPy | Distance calculations |
| JSON | Data storage and output |
| JSON Schema | Output validation |
| Pytest | Automated testing |
| Git | Version control |
| GitHub Actions | Workflow automation |

## Event Categories

Each event is assigned one of six categories.

| Category | Examples |
|---|---|
| `nightlife_music` | Concerts, festivals, DJ events |
| `sports` | Football, tennis, cycling |
| `culture` | Museums, exhibitions, theatre |
| `talks_university` | Lectures, conferences, seminars |
| `food_drinks` | Food markets, tastings, brunch |
| `other` | Events without a matching category |

## Project Structure

```text
st_gallen_event_pipeline/
├── .github/
│   └── workflows/
│       └── events.yml
├── data/
│   ├── events_raw.json
│   └── events.json
├── tests/
│   └── test_events.py
├── run.py
├── eventfrog.py
├── analysis.py
├── config.py
├── config.json
├── preview.py
├── event_schema.json
├── requirements.txt
├── .env.example
└── README.md
```

## Main Files

- `run.py` starts the extraction and processing steps.
- `eventfrog.py` requests events and locations from Eventfrog.
- `analysis.py` cleans, filters, categorizes, and validates events.
- `config.json` stores project settings.
- `config.py` loads the configuration.
- `event_schema.json` defines the expected output structure.
- `preview.py` generates a local browser preview.
- `tests/test_events.py` contains automated checks.

## Local Setup

### 1. Create a Python environment

Open the project folder in PyCharm.

In the terminal, run

```powershell
python -m venv .venv_new
```

Activate it

```powershell
.\.venv_new\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure the Eventfrog API key

Create a local `.env` file in the project folder.

Add your Eventfrog Public API key using this format

```text
EVENTFROG_API_KEY=your_api_key_here
```

Keep `.env` private and exclude it from Git.

### 4. Run the pipeline

```powershell
python run.py
```

This fetches event data, processes it, and saves the results to `data/events.json`.

## Configuration

Edit `config.json` to adjust the location and time window.

The default location settings are

```json
{
    "location": {
        "city": "St. Gallen",
        "country": "Switzerland",
        "latitude": 47.4245,
        "longitude": 9.3767,
        "radius_km": 15
    },
    "data_range": {
        "days_ahead": 30
    }
}
```

The API uses the coordinates and radius to request nearby events. The processing code checks the distance again.

## Run Tests

```powershell
python -m pytest -q
```

The tests check the saved output for unique IDs, required fields, valid categories, dates, coordinates, and schema compliance.

## Preview Events

After running the pipeline, generate the local browser preview.

```powershell
python preview.py
```

This creates `preview.html` and opens it in your browser.

To refresh the preview with newly collected events, run

```powershell
python run.py
python preview.py
```

## GitHub Actions

The workflow is located at `.github/workflows/events.yml`.

It is designed to run the pipeline weekly on Monday at 05:00 Zurich time. It can also be started manually from the GitHub Actions tab.

The workflow runs the pipeline, runs the tests, and attempts to save updated event data to the repository.

The workflow's automatic push is currently encountering HTTP 403. The local pipeline and the GitHub push are separate steps.

## Output

The main output file is

```text
data/events.json
```

It contains the generation timestamp and a list of processed events.

The original API data is saved locally in `data/events_raw.json`.

## Project Status

- Eventfrog integration completed
- Data processing implemented
- JSON validation implemented
- Automated tests passing locally
- Browser preview available
- GitHub workflow created
- Automatic GitHub push awaiting resolution