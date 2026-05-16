import json
def run_test():
    path = 'scraper_nha_xe/output/ket_qua_backup.json'
    with open(path, 'r', encoding='utf-8') as f:
        payload = json.load(f)
    print(json.dumps(payload[0], indent=2, ensure_ascii=False) if payload else "Empty")

if __name__ == '__main__':
    run_test()
