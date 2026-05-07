import json
import os
import shutil

root = '/Users/i/quiz_project'
db_json = os.path.join(root, 'db_questions.json')
db_img = os.path.join(root, 'db_images')
oop_json = os.path.join(root, 'oop_questions.json')
oop_img = os.path.join(root, 'oop_images')

with open(db_json, encoding='utf-8') as f:
    data = json.load(f)

start_q = 'Методика разработки программ, в основе которой лежит понятие объекта, как некоторой структуры, описывающей объект реального мира, его поведение'
start_idx = next((i for i, q in enumerate(data) if q.get('question') == start_q), None)
if start_idx is None:
    raise RuntimeError('OOP block start not found in db_questions.json')

db_part = data[:start_idx]
oop_part = data[start_idx:]

used = []
for q in oop_part:
    used.extend(q.get('question_images') or [])
    used.extend(q.get('answer_images') or [])

used_sorted = []
seen = set()
for name in used:
    if name and name not in seen:
        used_sorted.append(name)
        seen.add(name)

os.makedirs(oop_img, exist_ok=True)
name_map = {}
for idx, old_name in enumerate(used_sorted, 1):
    ext = os.path.splitext(old_name)[1] or '.png'
    new_name = f'image{idx}{ext}'
    src = os.path.join(db_img, old_name)
    dst = os.path.join(oop_img, new_name)
    if os.path.exists(src):
        shutil.copy2(src, dst)
    name_map[old_name] = new_name

for q in oop_part:
    q['question_images'] = [name_map.get(n, n) for n in (q.get('question_images') or [])]
    q['answer_images'] = [name_map.get(n, n) for n in (q.get('answer_images') or [])]

with open(db_json, 'w', encoding='utf-8') as f:
    json.dump(db_part, f, ensure_ascii=False, indent=2)

with open(oop_json, 'w', encoding='utf-8') as f:
    json.dump(oop_part, f, ensure_ascii=False, indent=2)

for file_name in os.listdir(db_img):
    if not file_name.startswith('image'):
        continue
    suffix = file_name[5:]
    digits = ''.join(ch for ch in suffix if ch.isdigit())
    if not digits:
        continue
    num = int(digits)
    if 27 <= num <= 44:
        file_path = os.path.join(db_img, file_name)
        if os.path.isfile(file_path):
            os.remove(file_path)

print(f'db_questions={len(db_part)}')
print(f'oop_questions={len(oop_part)}')
print(f'oop_images={len(os.listdir(oop_img))}')
