#!/usr/bin/env python3
"""
Script to fix all io_devices questions by generating proper:
- input.txt
- metadata.json
- evaluation/evaluation.py
- ref_answer/ref_answer.py
"""

import os
import re
import json

ORIGIN_BASE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/io_devices"
PARSED_BASE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/io_devices"

def extract_code_blocks(text):
    """Extract code blocks from markdown."""
    pattern = r'```(\w*)\n(.*?)```'
    matches = re.findall(pattern, text, re.DOTALL)
    return matches

def parse_original_question(content, category):
    """Parse the original question file and extract components."""
    result = {
        'title': '',
        'type': '',
        'difficulty': '',
        'topics': [],
        'task': '',
        'code_blocks': [],
        'test_harness': '',
        'buggy_code': '',
        'expected_answer': '',
        'expected_fix': '',
        'mcq_options': '',
        'correct_answer': '',
    }

    # Extract title
    title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if title_match:
        result['title'] = title_match.group(1).strip()

    # Extract type
    type_match = re.search(r'\*\*Type:\*\*\s*(.+)', content)
    if type_match:
        result['type'] = type_match.group(1).strip()

    # Extract difficulty
    diff_match = re.search(r'\*\*Difficulty:\*\*\s*(.+)', content)
    if diff_match:
        result['difficulty'] = diff_match.group(1).strip()

    # Extract topics
    topics_match = re.search(r'\*\*Topics:\*\*\s*(.+)', content)
    if topics_match:
        result['topics'] = [t.strip() for t in topics_match.group(1).split(',')]

    # Extract task
    task_match = re.search(r'\*\*Task:\*\*\s*\n(.+?)(?=\n```|\n\*\*)', content, re.DOTALL)
    if task_match:
        result['task'] = task_match.group(1).strip()

    # Extract context (for debugging)
    context_match = re.search(r'\*\*Context:\*\*\s*\n(.+?)(?=\n\*\*Buggy|\n```)', content, re.DOTALL)
    if context_match:
        result['context'] = context_match.group(1).strip()

    # Extract all code blocks
    result['code_blocks'] = extract_code_blocks(content)

    # Extract test harness
    test_harness_match = re.search(r'\*\*Test Harness:\*\*\s*\n```c\n(.*?)```', content, re.DOTALL)
    if test_harness_match:
        result['test_harness'] = test_harness_match.group(1)

    # Extract buggy code (for debugging)
    buggy_match = re.search(r'\*\*Buggy Code:\*\*\s*\n```c\n(.*?)```', content, re.DOTALL)
    if buggy_match:
        result['buggy_code'] = buggy_match.group(1)

    # Extract expected answer (for debugging)
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*(.+?)(?=\n\n|\n\*\*)', content, re.DOTALL)
    if answer_match:
        result['expected_answer'] = answer_match.group(1).strip()

    # Extract expected fix (for debugging)
    fix_match = re.search(r'\*\*Expected Fix:\*\*\s*\n```c\n(.*?)```', content, re.DOTALL)
    if fix_match:
        result['expected_fix'] = fix_match.group(1)

    # Extract MCQ answer line
    question1_match = re.search(r'\*\*Question 1:\*\*\s*(.+?)(?=\n\n|\n\*\*)', content, re.DOTALL)
    if question1_match:
        result['question1'] = question1_match.group(1).strip()

    return result

def get_total_tests(test_harness):
    """Extract the number of tests from test harness."""
    match = re.search(r'Score:\s*%d/(\d+)', test_harness)
    if match:
        return int(match.group(1))
    # Try to find from passed variable
    match = re.search(r'printf\("Score: %d/(\d+)', test_harness)
    if match:
        return int(match.group(1))
    return 4  # Default

def extract_buggy_lines(expected_answer):
    """Extract buggy line numbers from expected answer text."""
    if not expected_answer:
        return []

    lines = []

    # Look for "Line X" pattern
    single_match = re.search(r'Line\s+(\d+)', expected_answer)
    if single_match:
        lines.append(single_match.group(1))

    # Look for "Lines X-Y" pattern
    range_match = re.search(r'Lines?\s+(\d+)[-\s]+(\d+)', expected_answer)
    if range_match:
        start = int(range_match.group(1))
        end = int(range_match.group(2))
        lines = [str(i) for i in range(start, end + 1)]

    # Look for "Lines X, Y, Z" pattern
    list_match = re.search(r'Lines?\s+(\d+(?:\s*,\s*\d+)+)', expected_answer)
    if list_match:
        lines = re.findall(r'\d+', list_match.group(1))

    return lines

def generate_implementation_input(parsed, category):
    """Generate input.txt for implementation-type questions."""
    code_section = ""
    for lang, code in parsed['code_blocks']:
        if lang == 'c' and '__STUDENT_CODE__' not in code and 'main()' not in code:
            code_section = code
            break

    test_harness = parsed['test_harness']

    return f"""# {parsed['title']}

## Task

{parsed.get('task', '')}

## Required Implementation

```c
{code_section}
```

## Test Harness

The following test harness will be used to evaluate your implementation:

```c
{test_harness}
```

Implement the required functions. Your code will replace __STUDENT_CODE__ in the test harness.
"""

def generate_debugging_input(parsed):
    """Generate input.txt for debugging-type questions."""
    buggy_code = parsed.get('buggy_code', '')
    context = parsed.get('context', '')
    test_harness = parsed['test_harness']

    return f"""# {parsed['title']}

## Context

{context}

## Buggy Code

```c
{buggy_code}
```

## Questions

1. Identify the line(s) that contain the bug.
2. Provide the corrected implementation.

## Test Harness

Your fixed code will be tested with the following test harness:

```c
{test_harness}
```

Provide your answer in the following format:
1. Bug location: Line(s) X
2. Fixed code in a code block
"""

def generate_implementation_metadata(parsed, category):
    """Generate metadata.json for implementation questions."""
    return {
        "title": parsed['title'],
        "type": "IMPLEMENTATION",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "category": category
    }

def generate_debugging_metadata(parsed):
    """Generate metadata.json for debugging questions."""
    return {
        "title": parsed['title'],
        "type": "DEBUGGING",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "category": "debugging"
    }

def escape_for_python_string(s):
    """Escape backslashes in string so they are preserved in Python triple-quoted strings."""
    # Replace single backslashes with double backslashes
    return s.replace('\\', '\\\\')

def generate_implementation_evaluation(parsed, category):
    """Generate evaluation.py for implementation questions."""
    # Extract header code from test harness
    test_harness = parsed['test_harness']
    total_tests = get_total_tests(test_harness)

    # Add stdint.h if uint32_t is used but not included
    if 'uint32_t' in test_harness and '#include <stdint.h>' not in test_harness:
        test_harness = '#include <stdint.h>\n' + test_harness

    # Extract the part before __STUDENT_CODE__
    if '__STUDENT_CODE__' in test_harness:
        parts = test_harness.split('__STUDENT_CODE__')
        header = escape_for_python_string(parts[0].strip())
        main_part = escape_for_python_string(parts[1].strip()) if len(parts) > 1 else ''
    else:
        header = ""
        main_part = escape_for_python_string(test_harness)

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = \'\'\'
{header}
\'\'\'

TEST_HARNESS = \'\'\'
{main_part}
\'\'\'

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)

    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)

    return response

def evaluate(response: str) -> dict:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response)

    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            return {{
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }}

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return {{
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }}
            else:
                return {{
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }}
        except subprocess.TimeoutExpired:
            return {{
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }}
        except Exception as e:
            return {{
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }}


if __name__ == "__main__":
    test_code = """
    # Add test code here
    """
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

def generate_debugging_evaluation(parsed):
    """Generate evaluation.py for debugging questions."""
    test_harness = parsed['test_harness']
    total_tests = get_total_tests(test_harness)
    correct_lines = extract_buggy_lines(parsed.get('expected_answer', ''))

    # Check if pthread is needed
    needs_pthread = 'pthread' in test_harness

    # Add stdint.h if uint32_t is used but not included
    if 'uint32_t' in test_harness and '#include <stdint.h>' not in test_harness:
        test_harness = '#include <stdint.h>\n' + test_harness

    # Extract the part before __STUDENT_CODE__
    if '__STUDENT_CODE__' in test_harness:
        parts = test_harness.split('__STUDENT_CODE__')
        header = escape_for_python_string(parts[0].strip())
        main_part = escape_for_python_string(parts[1].strip()) if len(parts) > 1 else ''
    else:
        header = ""
        main_part = escape_for_python_string(test_harness)

    correct_lines_str = str(correct_lines)
    gcc_flags = "'-pthread', " if needs_pthread else ""

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = \'\'\'
{header}
\'\'\'

TEST_HARNESS = \'\'\'
{main_part}
\'\'\'

CORRECT_LINES = {correct_lines_str}

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return response

def check_line_answer(response: str) -> bool:
    """Check if response identifies any of the correct buggy lines."""
    if not CORRECT_LINES:
        return True  # No line check required
    response_lower = response.lower()
    for line in CORRECT_LINES:
        if re.search(r'line\\s*' + line + r'\\b', response_lower):
            return True
        if re.search(r'\\b' + line + r'\\b', response):
            return True
    return False

def evaluate(response: str) -> dict:
    """Evaluate debugging answer: line identification + code fix."""
    results = {{"line_correct": False, "code_score": 0.0}}

    # Check line identification (50% weight)
    results["line_correct"] = check_line_answer(response)

    # Check code fix (50% weight)
    student_code = extract_c_code(response)
    if not student_code.strip():
        line_score = 0.5 if results["line_correct"] else 0.0
        return {{"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": "No code found"}}

    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, {gcc_flags}'-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            line_score = 0.5 if results["line_correct"] else 0.0
            return {{"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": compile_result.stderr}}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                line_score = 0.5 if results["line_correct"] else 0.0
                final_score = line_score + (0.5 * code_score)
                return {{"score": final_score, "line_correct": results["line_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}}
            line_score = 0.5 if results["line_correct"] else 0.0
            return {{"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Could not parse score", "output": output}}
        except subprocess.TimeoutExpired:
            line_score = 0.5 if results["line_correct"] else 0.0
            return {{"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            line_score = 0.5 if results["line_correct"] else 0.0
            return {{"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    test_code = """
    # Add test code here
    """
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

def generate_implementation_ref_answer(parsed, category):
    """Generate ref_answer.py for implementation questions."""
    # Try to find reference implementation in the original
    ref_impl = ""

    # Look for expected fix or any complete implementation
    if parsed.get('expected_fix'):
        ref_impl = parsed['expected_fix']

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

REFERENCE_IMPLEMENTATION = \'\'\'
{ref_impl}
\'\'\'

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


if __name__ == "__main__":
    print(get_reference_answer())
'''

def generate_debugging_ref_answer(parsed):
    """Generate ref_answer.py for debugging questions."""
    correct_lines = extract_buggy_lines(parsed.get('expected_answer', ''))
    expected_fix = parsed.get('expected_fix', '')
    correct_lines_str = str(correct_lines)

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

CORRECT_LINES = {correct_lines_str}

REFERENCE_FIX = \'\'\'
{expected_fix}
\'\'\'

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {{
        "lines": CORRECT_LINES,
        "fix": REFERENCE_FIX
    }}


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Bug on line(s): {{answer['lines']}}")
    print(f"Fix:\\n{{answer['fix']}}")
'''

def process_question(category, question_num):
    """Process a single question."""
    origin_file = os.path.join(ORIGIN_BASE, category, f"question_{question_num:02d}.txt")
    parsed_dir = os.path.join(PARSED_BASE, category, f"question_{question_num:02d}")

    if not os.path.exists(origin_file):
        print(f"  Skipping {category}/question_{question_num:02d} - origin file not found")
        return False

    if not os.path.exists(parsed_dir):
        print(f"  Skipping {category}/question_{question_num:02d} - parsed dir not found")
        return False

    # Read original
    with open(origin_file, 'r') as f:
        original_content = f.read()

    # Parse
    parsed = parse_original_question(original_content, category)

    # Generate files based on category
    if category == 'debugging':
        input_txt = generate_debugging_input(parsed)
        metadata = generate_debugging_metadata(parsed)
        evaluation = generate_debugging_evaluation(parsed)
        ref_answer = generate_debugging_ref_answer(parsed)
    else:
        input_txt = generate_implementation_input(parsed, category)
        metadata = generate_implementation_metadata(parsed, category)
        evaluation = generate_implementation_evaluation(parsed, category)
        ref_answer = generate_implementation_ref_answer(parsed, category)

    # Write files
    with open(os.path.join(parsed_dir, 'input.txt'), 'w') as f:
        f.write(input_txt)

    with open(os.path.join(parsed_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    eval_dir = os.path.join(parsed_dir, 'evaluation')
    os.makedirs(eval_dir, exist_ok=True)
    with open(os.path.join(eval_dir, 'evaluation.py'), 'w') as f:
        f.write(evaluation)

    ref_dir = os.path.join(parsed_dir, 'ref_answer')
    os.makedirs(ref_dir, exist_ok=True)
    with open(os.path.join(ref_dir, 'ref_answer.py'), 'w') as f:
        f.write(ref_answer)

    print(f"  Processed {category}/question_{question_num:02d}")
    return True

def main():
    categories = {
        'basic_implementation': 22,
        'debugging': 12,
        'new_feature_development': 12,
        'performance_optimizations': 12,
    }

    for category, num_questions in categories.items():
        print(f"\nProcessing {category}...")
        for i in range(1, num_questions + 1):
            process_question(category, i)

if __name__ == "__main__":
    main()
