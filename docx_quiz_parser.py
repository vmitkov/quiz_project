import os
from docx import Document
from docx2txt import process
import base64
from PIL import Image
from io import BytesIO

def extract_images(docx_path, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    # docx2txt extracts images to output_dir
    process(docx_path, output_dir)
    # Return list of image filenames
    return [f for f in os.listdir(output_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif'))]

def parse_docx_questions(docx_path, image_dir):
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    doc = Document(docx_path)
    if not os.path.exists(image_dir):
        os.makedirs(image_dir)
    questions = []
    current_q = None
    last_type = None  # 'question' or 'answer'
    last_answer_idx = None
    image_counter = 1
    # Walk through all elements in document order
    # Define required namespaces
    nsmap = {
        'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
        'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    }
    for block in doc.element.body:
        if block.tag.endswith('p'):
            para = block
            text = ''.join([node.text or '' for node in para.iter() if node.tag.endswith('t')]).strip()
            if text.startswith('<question>'):
                if current_q:
                    questions.append(current_q)
                current_q = {'question': text[len('<question>'):].strip(), 'answers': [], 'question_images': [], 'answer_images': []}
                last_type = 'question'
                last_answer_idx = None
            elif text.startswith('<variant>'):
                if current_q:
                    current_q['answers'].append(text[len('<variant>'):].strip())
                    last_type = 'answer'
                    last_answer_idx = len(current_q['answers']) - 1
            elif text:
                if current_q:
                    if last_type == 'question':
                        current_q['question'] += ' ' + text
                    elif last_type == 'answer' and last_answer_idx is not None:
                        current_q['answers'][last_answer_idx] += ' ' + text
            # Check for images in this paragraph
            for drawing in para.findall('.//w:drawing', namespaces=nsmap):
                for blip in drawing.findall('.//a:blip', namespaces=nsmap):
                    rId = blip.attrib.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
                    if rId:
                        rel = doc.part.rels[rId]
                        img_ext = rel.target_ref.split('.')[-1]
                        img_name = f'image{image_counter}.{img_ext}'
                        image_counter += 1
                        with open(os.path.join(image_dir, img_name), 'wb') as f:
                            f.write(rel.target_part.blob)
                        if current_q:
                            if last_type == 'question':
                                current_q['question_images'].append(img_name)
                            elif last_type == 'answer' and last_answer_idx is not None:
                                if 'answer_images' not in current_q:
                                    current_q['answer_images'] = []
                                current_q['answer_images'].append(img_name)
    if current_q:
        questions.append(current_q)
    return questions

def main():
    docx_path = 'db-questions.docx'
    image_dir = 'db_images'
    questions = parse_docx_questions(docx_path, image_dir)
    # Output as JSON for quiz usage
    import json
    with open('db_questions.json', 'w', encoding='utf-8') as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    main()
