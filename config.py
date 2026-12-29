import json
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "config.json"

def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        config = json.load(file)
        return config

if __name__ == "__main__":
    settings = load_config()

    print(settings["location"]["city"])
    print(settings["location"]["radius_km"])
    print(settings["categories"])