import json
import os

file_path = "route.json"

if not os.path.exists(file_path):
    print(f"Error: {file_path} not found.")
    exit(1)

with open(file_path, 'r', encoding='utf-8') as f:
    try:
        data = json.load(f)
    except Exception as e:
        print(f"Error parsing JSON: {e}")
        exit(1)

# Handle potential nested 'data' key or list
routes = data.get('data', data) if isinstance(data, dict) else data

results_id = []
results_name = []

for route in routes:
    from_id = route.get('from_id')
    to_id = route.get('to_id')
    name = route.get('name', '')
    
    # Check ID condition
    if from_id == 178500 and to_id == 182714:
        results_id.append({
            'id': route.get('id'),
            'name': name,
            'from_id': from_id,
            'to_id': to_id,
            'route_id': route.get('route_id')
        })
    
    # Check Name condition
    if 'Hà Nội' in name and 'Đà Nẵng' in name:
        results_name.append({
            'id': route.get('id'),
            'name': name,
            'from_id': from_id,
            'to_id': to_id,
            'route_id': route.get('route_id')
        })

print("--- Routes with from_id == 178500 and to_id == 182714 ---")
for r in results_id:
    print(r)

print("\n--- Routes with 'Hà Nội' and 'Đà Nẵng' in name ---")
for r in results_name:
    print(r)
