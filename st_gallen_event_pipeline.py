import json
from pathlib import Path
output_path = Path(__file__).parent / "data" / "events.json"
with open(output_path, "w", encoding="utf-8") as file: json.dump(events, file, indent=4, ensure_ascii=False)