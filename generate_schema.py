import json
from pathlib import Path
from genson import SchemaBuilder

# Locate pur files
base_path = Path(__file__).parent
data_path = base_path/ "data" / "events.json"

with open(data_path, "r", encoding="utf-8") as file:
    event_data = json.load(file)

schema_path = base_path / "event_schema.json"

# Create a schema builder
builder = SchemaBuilder(
    schema_uri="https://json-schema.org/draft/2020-12/schema"
)

# Analyse our JSON data
builder.add_object(event_data)

#Generate the JSON schema
schema = builder.to_schema()
schema["properties"]["events"]["items"]["properties"]["price_min_chf"] = { "type": ["number", "null"]}
schema["properties"]["events"]["items"]["properties"]["price_max_chf"] = { "type": ["number", "null"]}
#save the generated schema
with open (schema_path, "w", encoding="utf-8") as file:
    json.dump(schema, file, indent=4, ensure_ascii=False)

print(" JSON SCHEMA GENERATE SUCCESSFULLY!")
print(json.dumps(schema, indent=4))
print("SCHEMA URI:", schema.get("$schema"))
print("SCHEMA PATH:", schema_path.resolve())

