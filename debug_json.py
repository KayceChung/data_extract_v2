import json

file_path = "route.json"
with open(file_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

routes = data.get('data', data) if isinstance(data, dict) else data

print(f"Total routes: {len(routes)}")
if len(routes) > 0:
    print(f"Sample route keys: {routes[0].keys()}")
    print(f"Sample route name: {routes[0].get('name')}")
