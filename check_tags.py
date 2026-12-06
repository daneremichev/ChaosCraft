import json
import urllib.request

url = "https://raw.githubusercontent.com/repoe-fork/poe2/master/data/mods.json"
print("Скачиваем сырой файл с GitHub (подождите пару секунд)...")

with urllib.request.urlopen(url) as response:
    raw_data = json.loads(response.read().decode('utf-8'))

print("Ищем моды, связанные с Waystones...")
found = False

for mod_id, details in raw_data.items():
    # Проверяем, есть ли в спавн-весах тег waystone или map
    spawn_weights = details.get("spawn_weights", [])
    for sw in spawn_weights:
        tag = sw.get("tag", "").lower()
        if "waystone" in tag or "map" in tag:
            print(f"✅ Найден ID: {mod_id}")
            print(f"Домен (domain): {details.get('domain')}")
            print(f"Тип (generation_type): {details.get('generation_type')}")
            print(f"Теги (spawn_weights): {spawn_weights}")
            print(f"Текст: {details.get('text') or details.get('stat_text')}")
            print("-" * 40)
            found = True
            break # Покажем первый попавшийся и остановимся
    if found:
        break

if not found:
    print("Ничего не найдено. Возможно, они помечены иначе.")
