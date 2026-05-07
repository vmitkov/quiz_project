import argparse
import json
import os
import re
from docx import Document


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def parse_docx_questions(docx_path: str, image_dir: str, start_image_num: int):
    doc = Document(docx_path)
    nsmap = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    }

    questions = []
    current_q = None
    last_type = None
    last_answer_idx = None
    image_counter = start_image_num

    for block in doc.element.body:
        if not block.tag.endswith("p"):
            continue

        para = block
        text = "".join([node.text or "" for node in para.iter() if node.tag.endswith("t")]).strip()

        if text.startswith("<question>"):
            if current_q:
                questions.append(current_q)
            current_q = {
                "question": text[len("<question>"):].strip(),
                "answers": [],
                "question_images": [],
                "answer_images": [],
            }
            last_type = "question"
            last_answer_idx = None

        elif text.startswith("<variant>"):
            if current_q:
                current_q["answers"].append(text[len("<variant>"):].strip())
                last_type = "answer"
                last_answer_idx = len(current_q["answers"]) - 1

        elif text and current_q:
            if last_type == "question":
                current_q["question"] += " " + text
            elif last_type == "answer" and last_answer_idx is not None:
                current_q["answers"][last_answer_idx] += " " + text

        for drawing in para.findall(".//w:drawing", namespaces=nsmap):
            for blip in drawing.findall(".//a:blip", namespaces=nsmap):
                r_id = blip.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
                if not r_id:
                    continue
                rel = doc.part.rels[r_id]
                img_ext = rel.target_ref.split(".")[-1]
                img_name = f"image{image_counter}.{img_ext}"
                image_counter += 1

                img_path = os.path.join(image_dir, img_name)
                with open(img_path, "wb") as f:
                    f.write(rel.target_part.blob)

                if current_q:
                    if last_type == "question":
                        current_q["question_images"].append(img_name)
                    elif last_type == "answer" and last_answer_idx is not None:
                        current_q["answer_images"].append(img_name)

    if current_q:
        questions.append(current_q)

    return questions


def next_image_number(image_dir: str) -> int:
    nums = []
    for name in os.listdir(image_dir):
        m = re.fullmatch(r"image(\d+)\.[^.]+", name, flags=re.IGNORECASE)
        if m:
            nums.append(int(m.group(1)))
    return (max(nums) if nums else 0) + 1


def main():
    parser = argparse.ArgumentParser(description="Import and merge DOCX quiz questions into db_questions.json")
    parser.add_argument("docx_path")
    parser.add_argument("--json", default="db_questions.json")
    parser.add_argument("--images", default="db_images")
    args = parser.parse_args()

    json_path = os.path.abspath(args.json)
    image_dir = os.path.abspath(args.images)
    docx_path = os.path.abspath(args.docx_path)

    os.makedirs(image_dir, exist_ok=True)

    with open(json_path, encoding="utf-8") as f:
        existing = json.load(f)

    existing_questions = {normalize(item.get("question", "")) for item in existing}
    start_num = next_image_number(image_dir)

    parsed = parse_docx_questions(docx_path, image_dir, start_num)

    added = []
    skipped_duplicates = 0
    skipped_invalid = 0

    for item in parsed:
        item["question"] = normalize(item.get("question", ""))
        item["answers"] = [normalize(a) for a in item.get("answers", []) if normalize(a)]

        if not item["question"] or len(item["answers"]) < 2:
            skipped_invalid += 1
            continue

        key = item["question"]
        if key in existing_questions:
            skipped_duplicates += 1
            continue

        existing_questions.add(key)
        added.append(item)

    existing.extend(added)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    print(f"Parsed: {len(parsed)}")
    print(f"Added: {len(added)}")
    print(f"Skipped duplicates: {skipped_duplicates}")
    print(f"Skipped invalid: {skipped_invalid}")
    print(f"Total in JSON: {len(existing)}")


if __name__ == "__main__":
    main()
