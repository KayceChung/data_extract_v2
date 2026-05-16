import json

file_path = "route.json"
with open(file_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

routes = data.get('data', data) if isinstance(data, dict) else data

print("All found Name/IDs:")
for i, r in enumerate(routes):
    print(f"{i}. Name: {r.get('name')} | from_id: {r.get('from_id')} | to_id: {r.get('to_id')}")
