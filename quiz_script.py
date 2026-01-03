
import random

def load_questions_from_file(filename):
    questions = []
    import re
    def split_escaped(text, sep):
        # Split on sep, but not if preceded by \
        parts = []
        current = ''
        escape = False
        for c in text:
            if escape:
                current += c
                escape = False
            elif c == '\\':
                escape = True
            elif c == sep:
                parts.append(current)
                current = ''
            else:
                current += c
        parts.append(current)
        return parts

    with open(filename, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            # Split on unescaped |
            parts = split_escaped(line, '|')
            if len(parts) != 3:
                continue
            question_text = parts[0].replace('\\|', '|')
            variants = [v.replace('\\|', '|') for v in split_escaped(parts[1], ';')]
            try:
                correct = int(parts[2])
            except ValueError:
                continue
            questions.append({
                "question": question_text,
                "variants": variants,
                "correct": correct
            })
    return questions

import os

# Prompt user to choose the questions file
while True:
    print("Доступные файлы с вопросами:")
    files = [f for f in os.listdir('.') if f.endswith('.txt')]
    for idx, fname in enumerate(files, 1):
        print(f"  {idx}. {fname}")
    file_choice = input(f"Из какого файла загрузить вопросы? (1-{len(files)}): ")
    try:
        file_idx = int(file_choice) - 1
        if 0 <= file_idx < len(files):
            questions_file = files[file_idx]
            break
        else:
            print(f"Введите число от 1 до {len(files)}.")
    except ValueError:
        print("Введите корректное число.")

questions = load_questions_from_file(questions_file)
random.shuffle(questions)
results = []

# Prompt user for number of questions to answer this session
while True:
    try:
        num_questions = int(input(f"Сколько вопросов вы хотите пройти? (1-{len(questions)}): "))
        if 1 <= num_questions <= len(questions):
            break
        else:
            print(f"Введите число от 1 до {len(questions)}.")
    except ValueError:
        print("Введите корректное число.")

for idx, q in enumerate(questions[:num_questions], 1):
    print(f"{idx}. {q['question']}")
    variants = list(enumerate(q['variants']))
    random.shuffle(variants)
    for i, (orig_idx, variant) in enumerate(variants):
        print(f"  {i+1}. {variant}")
    answer = input("Ваш ответ (введите номер): ")
    try:
        answer_idx = int(answer) - 1
        chosen_orig_idx = variants[answer_idx][0]
        is_correct = (chosen_orig_idx == q['correct'])
    except (ValueError, IndexError):
        is_correct = False
    results.append({
        "question": q['question'],
        "your_answer": q['variants'][variants[answer_idx][0]] if 0 <= answer_idx < len(variants) else "-",
        "correct_answer": q['variants'][q['correct']],
        "is_correct": is_correct
    })
    print("Верно!" if is_correct else f"Неверно. Правильный ответ: {q['variants'][q['correct']]}")
    print()

# Report
print("\nРезультаты:")
correct_count = 0
for i, r in enumerate(results, 1):
    print(f"{i}. {r['question']}")
    print(f"   Ваш ответ: {r['your_answer']}")
    print(f"   Правильный ответ: {r['correct_answer']}")
    print(f"   {'Верно' if r['is_correct'] else 'Неверно'}\n")
    if r['is_correct']:
        correct_count += 1

print(f"Всего правильных ответов: {correct_count} / {len(results)}")

# Detailed report for all wrong answers
wrong_answers = [r for r in results if not r['is_correct']]
if wrong_answers:
    print("\nПодробный отчет по неправильным ответам:")
    for i, r in enumerate(wrong_answers, 1):
        print(f"{i}. {r['question']}")
        print(f"   Ваш ответ: {r['your_answer']}")
        print(f"   Правильный ответ: {r['correct_answer']}")
else:
    print("\nВы правильно ответили на все вопросы!")
