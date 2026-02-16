#!/usr/bin/env python3
"""Script to fix all io_devices/basic_understanding questions."""

import os
import re
import json

ORIGIN = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/io_devices/basic_understanding"
PARSED = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/io_devices/basic_understanding"

def fix_question(i):
    origin_file = os.path.join(ORIGIN, f"question_{i:02d}.txt")
    parsed_dir = os.path.join(PARSED, f"question_{i:02d}")

    if not os.path.exists(origin_file) or not os.path.exists(parsed_dir):
        print(f"Skipping question_{i:02d}")
        return

    with open(origin_file, 'r') as f:
        content = f.read()

    title = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    title = title.group(1).strip() if title else f"Question {i}"

    qtype = re.search(r'\*\*Type:\*\*\s*(.+)', content)
    qtype = qtype.group(1).strip() if qtype else "MULTIPLE_CHOICE"

    diff = re.search(r'\*\*Difficulty:\*\*\s*(.+)', content)
    diff = diff.group(1).strip() if diff else "Medium"

    topics = re.search(r'\*\*Topics:\*\*\s*(.+)', content)
    topics = [t.strip() for t in topics.group(1).split(',')] if topics else []

    answer = re.search(r'\*\*Expected Answer:\*\*\s*(\S+)', content)
    answer = answer.group(1).strip() if answer else ""

    if qtype == "CALCULATION":
        # For calculation questions, extract question up to expected answer
        question = re.search(r'\*\*Question:\*\*\s*\n(.+?)(?=\n\*\*Expected|\n\*\*Evaluation|$)', content, re.DOTALL)
        question = question.group(1).strip() if question else ""
        options = ""
    else:
        # For MCQ, extract question and options separately
        question = re.search(r'\*\*Question:\*\*\s*\n(.+?)(?=\n[A-D]\)|$)', content, re.DOTALL)
        question = question.group(1).strip() if question else ""
        options = re.search(r'([A-D]\).+?)(?=\n\n\*\*Expected|\n\*\*Expected|$)', content, re.DOTALL)
        options = options.group(1).strip() if options else ""

    # Write input.txt
    if options:
        input_txt = f"# {title}\n\n## Task\n\n{question}\n\n{options}\n"
    else:
        input_txt = f"# {title}\n\n## Task\n\n{question}\n"
    with open(os.path.join(parsed_dir, 'input.txt'), 'w') as f:
        f.write(input_txt)

    # Write metadata.json
    metadata = {"title": title, "type": qtype, "difficulty": diff, "topics": topics, "category": "basic_understanding"}
    with open(os.path.join(parsed_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    # Write evaluation.py
    eval_dir = os.path.join(parsed_dir, 'evaluation')
    os.makedirs(eval_dir, exist_ok=True)

    if qtype == "CALCULATION":
        eval_code = f'''#!/usr/bin/env python3
import re

def extract_number(response):
    numbers = re.findall(r'[\\d,]+\\.?\\d*', response.replace(',', ''))
    for n in reversed(numbers):
        try:
            return float(n)
        except:
            pass
    return None

def evaluate(response):
    expected = {answer}
    parsed = extract_number(response)
    if parsed is None:
        return {{"score": 0.0, "error": "No number found"}}
    correct = abs(parsed - expected) / expected < 0.05 if expected != 0 else parsed == 0
    return {{"score": 1.0 if correct else 0.0, "expected": expected, "parsed": parsed}}

if __name__ == "__main__":
    print(evaluate("{answer}"))
'''
    else:  # MCQ
        eval_code = f'''#!/usr/bin/env python3
import re

def extract_letter(response):
    response = response.strip().upper()
    patterns = [r'\\b([A-D])\\)', r'\\b([A-D])\\.', r'answer[:\\s]+([A-D])\\b', r'^([A-D])$', r'\\b([A-D])\\b']
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return ''

def evaluate(response):
    expected = "{answer}"
    parsed = extract_letter(response)
    return {{"score": 1.0 if parsed == expected else 0.0}}

if __name__ == "__main__":
    print(evaluate("{answer}"))
'''

    with open(os.path.join(eval_dir, 'evaluation.py'), 'w') as f:
        f.write(eval_code)

    # Write ref_answer.py
    ref_dir = os.path.join(parsed_dir, 'ref_answer')
    os.makedirs(ref_dir, exist_ok=True)
    ref_code = f'''#!/usr/bin/env python3
def get_reference_answer():
    return "{answer}"

if __name__ == "__main__":
    print(get_reference_answer())
'''
    with open(os.path.join(ref_dir, 'ref_answer.py'), 'w') as f:
        f.write(ref_code)

    # Write output_structure.py
    output_struct = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str
'''
    with open(os.path.join(parsed_dir, 'output_structure.py'), 'w') as f:
        f.write(output_struct)

    print(f"Processed question_{i:02d}")

if __name__ == "__main__":
    for i in range(1, 28):
        fix_question(i)
    print("Done!")
