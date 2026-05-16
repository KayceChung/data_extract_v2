import json

file_path = "route.json"
with open(file_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

routes = data.get('data', data) if isinstance(data, dict) else data

results_id = []
results_name = []

for route in routes:
    from_id = route.get('from_id')
    to_id = route.get('to_id')
    name = route.get('name', '')
    
    # Check ID condition
    if (from_id == 178500 and to_id == 182714) or (from_id == 182714 and to_id == 178500):
        results_id.append({
            'id': route.get('id'),
            'name': name,
            'from_id': from_id,
            'to_id': to_id,
            'route_id': route.get('route_id')
        })
    
    # Check Name condition (case insensitive or partial)
    if 'Hà Nội' in name and 'Đà Nẵng' in name:
        results_name.append({
            'id': route.get('id'),
            'name': name,
            'from_id': from_id,
            'to_id': to_id,
            'route_id': route.get('route_id')
        })

print("--- Exact Matches or Reverses (Hà Nội <-> Đà Nẵng IDs) ---")
for r in results_id:
    print(r)

print("\n--- 'Hà Nội' and 'Đà Nẵng' in name ---")
for r in results_name:
    print(r)
