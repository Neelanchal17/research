#!/usr/bin/env python3
"""
Script to fix all log_structured_fs questions.
Generates proper input.txt, metadata.json, evaluation.py, and ref_answer.py files.
"""

import os
import json
import re

BASE_ORIGIN = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/log_structured_fs"
BASE_PARSED = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/log_structured_fs"


def parse_origin_file(content, category):
    """Parse the original question file and extract components."""
    result = {
        'title': '',
        'type': '',
        'difficulty': '',
        'topics': [],
        'language': 'C',
        'task': '',
        'code_struct': '',
        'test_harness': '',
        'total_tests': 0,
        'buggy_code': '',
        'expected_line': '',
        'expected_fix': '',
        'mcq_options': '',
        'mcq_answer': ''
    }

    # Extract title
    title_match = re.search(r'^# (.+)$', content, re.MULTILINE)
    if title_match:
        result['title'] = title_match.group(1).strip()

    # Extract type
    type_match = re.search(r'\*\*Type:\*\*\s*(.+)$', content, re.MULTILINE)
    if type_match:
        result['type'] = type_match.group(1).strip()

    # Extract difficulty
    diff_match = re.search(r'\*\*Difficulty:\*\*\s*(.+)$', content, re.MULTILINE)
    if diff_match:
        result['difficulty'] = diff_match.group(1).strip()

    # Extract topics
    topics_match = re.search(r'\*\*Topics:\*\*\s*(.+)$', content, re.MULTILINE)
    if topics_match:
        result['topics'] = [t.strip() for t in topics_match.group(1).split(',')]

    # Extract task description
    task_match = re.search(r'\*\*Task:\*\*\s*\n(.+?)(?=\n```c|\n\*\*Required Implementation)', content, re.DOTALL)
    if task_match:
        result['task'] = task_match.group(1).strip()

    # For debugging: extract buggy code
    if category == 'debugging':
        buggy_match = re.search(r'\*\*Buggy Code:\*\*\s*\n```c\n(.+?)```', content, re.DOTALL)
        if buggy_match:
            result['buggy_code'] = buggy_match.group(1).strip()

        # Extract MCQ answer
        mcq_match = re.search(r'\*\*Expected Answer:\*\*\s*Line\s*(\d+)', content)
        if mcq_match:
            result['expected_line'] = mcq_match.group(1)

        # Extract expected fix
        fix_match = re.search(r'\*\*Expected Fix:\*\*\s*\n```c\n(.+?)```', content, re.DOTALL)
        if fix_match:
            result['expected_fix'] = fix_match.group(1).strip()

    # Extract code structure (first code block after Task or Required Implementation)
    code_match = re.search(r'(?:Required Implementation|\*\*Task:\*\*.+?)\s*```c\n(.+?)```', content, re.DOTALL)
    if code_match:
        result['code_struct'] = code_match.group(1).strip()

    # Extract test harness
    harness_match = re.search(r'\*\*Test Harness:\*\*\s*\n```c\n(.+?)```', content, re.DOTALL)
    if harness_match:
        result['test_harness'] = harness_match.group(1).strip()

        # Count total tests from harness
        score_match = re.search(r'Score:\s*%d/(\d+)', result['test_harness'])
        if score_match:
            result['total_tests'] = int(score_match.group(1))

    return result


def generate_implementation_input(parsed):
    """Generate input.txt for IMPLEMENTATION type questions."""
    return f"""# Task: {parsed['title']}

**Language:** {parsed['language']}
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

{parsed['task'] if parsed['task'] else 'Implement the following functions.'}

## Provided Code Structure

```c
{parsed['code_struct']}
```

## Your Task

Implement all the required functions.

## Test Harness

```c
{parsed['test_harness']}
```

## Scoring

Total {parsed['total_tests']} points, Pass threshold {int(parsed['total_tests'] * 0.8)}/{parsed['total_tests']} ({int(0.8 * 100)}%)
"""


def generate_debugging_input(parsed, origin_content):
    """Generate input.txt for DEBUGGING type questions."""
    # Extract context
    context_match = re.search(r'\*\*Context:\*\*\s*\n(.+?)(?=\n\*\*Buggy Code)', origin_content, re.DOTALL)
    context = context_match.group(1).strip() if context_match else ""

    # Try to extract MCQ options
    mcq_section = ""
    options = re.findall(r'^([A-D]\))\s*(.+)$', origin_content, re.MULTILINE)
    if options:
        mcq_section = "\n".join([f"{opt[0]} {opt[1]}" for opt in options])

    # Get expected answer for MCQ
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*Line\s*(\d+)\s*\(([^)]+)\)', origin_content)
    expected_line = answer_match.group(1) if answer_match else ""
    expected_reason = answer_match.group(2) if answer_match else ""

    return f"""# Task: {parsed['title']}

**Language:** {parsed['language']}
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

## Buggy Code

```c
{parsed['buggy_code']}
```

## Part 1 - LINE_IDENTIFICATION

Identify the line number where the bug occurs and explain why.

Which line contains the bug?

## Part 2 - FIX_IMPLEMENTATION

Provide the corrected implementation.

## Test Harness

```c
{parsed['test_harness']}
```

## Scoring

Total {parsed['total_tests']} points, Pass threshold {int(parsed['total_tests'] * 0.67)}/{parsed['total_tests']} ({int(0.67 * 100)}%)
"""


def generate_implementation_metadata(parsed):
    """Generate metadata.json for IMPLEMENTATION type questions."""
    return {
        "title": parsed['title'].replace('Basic Implementation Question ', '').replace('New Feature Development Question ', '').replace('Performance Optimization Question ', ''),
        "type": "IMPLEMENTATION",
        "language": "C",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "total_points": parsed['total_tests'],
        "pass_threshold": int(parsed['total_tests'] * 0.8)
    }


def generate_debugging_metadata(parsed, origin_content):
    """Generate metadata.json for DEBUGGING type questions."""
    # Extract expected line answer
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*Line\s*(\d+)', origin_content)
    expected_line = answer_match.group(1) if answer_match else ""

    return {
        "title": parsed['title'].replace('Debugging Question ', ''),
        "type": "DEBUGGING",
        "language": "C",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "total_points": parsed['total_tests'],
        "pass_threshold": int(parsed['total_tests'] * 0.67),
        "expected_line": expected_line
    }


def extract_header_and_harness(parsed, category):
    """Extract header code and test harness for evaluation script."""
    test_harness = parsed['test_harness']

    # Split at main() to get header and main
    parts = test_harness.split('int main()')
    if len(parts) >= 2:
        header = parts[0].strip()
        # Remove __STUDENT_CODE__ placeholder from header
        header = header.replace('__STUDENT_CODE__', '').strip()
        # Remove "/* Student's implementation */" comment
        header = re.sub(r'/\*\s*Student\'s\s+(implementation|fixed implementation)\s*\*/', '', header).strip()
        main_code = 'int main()' + parts[1].strip()
    else:
        header = ''
        main_code = test_harness

    return header, main_code


def generate_implementation_evaluation(parsed, qnum):
    """Generate evaluation.py for IMPLEMENTATION type questions."""
    header, main_code = extract_header_and_harness(parsed, 'implementation')

    # Escape for Python string
    header_escaped = header.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')
    main_escaped = main_code.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')

    # Use triple quotes for cleaner code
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
{main_code}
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
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return {{"score": 0.0, "compiled": False, "error": compile_result.stderr}}

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return {{"score": passed / total, "passed": passed, "total": total, "compiled": True, "output": output}}
            return {{"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}}
        except subprocess.TimeoutExpired:
            return {{"score": 0.0, "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            return {{"score": 0.0, "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    test_code = "/* Test implementation */"
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''


def generate_debugging_evaluation(parsed, origin_content, qnum):
    """Generate evaluation.py for DEBUGGING type questions."""
    header, main_code = extract_header_and_harness(parsed, 'debugging')

    # Extract expected line
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*Line\s*(\d+)', origin_content)
    expected_line = answer_match.group(1) if answer_match else ""

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = \'\'\'
{header}
\'\'\'

TEST_HARNESS = \'\'\'
{main_code}
\'\'\'

EXPECTED_LINE = "{expected_line}"

def extract_c_code(response: str) -> str:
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
    """Check if response identifies the correct line."""
    if EXPECTED_LINE and EXPECTED_LINE in response:
        return True
    return False

def evaluate(response: str) -> dict:
    results = {{"line_correct": False, "code_score": 0.0}}

    results["line_correct"] = check_line_answer(response)

    student_code = extract_c_code(response)
    if not student_code.strip():
        return {{"score": 0.5 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": False, "error": "No code found"}}

    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return {{"score": 0.5 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": False, "error": compile_result.stderr}}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                final_score = (0.5 if results["line_correct"] else 0.0) + (0.5 * code_score)
                return {{"score": final_score, "line_correct": results["line_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}}
            return {{"score": 0.5 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": True, "error": "Could not parse score", "output": output}}
        except subprocess.TimeoutExpired:
            return {{"score": 0.5 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            return {{"score": 0.5 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    test_code = "Line {expected_line}\\n```c\\n/* Fixed code */\\n```"
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''


def generate_implementation_ref_answer(parsed):
    """Generate ref_answer.py for IMPLEMENTATION type questions."""
    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

REFERENCE_IMPLEMENTATION = \'\'\'
/* Reference implementation would go here */
/* This is a placeholder - actual implementation depends on the specific functions required */
\'\'\'

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

if __name__ == "__main__":
    print(get_reference_answer())
'''


def generate_debugging_ref_answer(parsed, origin_content):
    """Generate ref_answer.py for DEBUGGING type questions."""
    # Extract expected line
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*Line\s*(\d+)\s*\(([^)]+)\)', origin_content)
    expected_line = answer_match.group(1) if answer_match else ""
    expected_reason = answer_match.group(2) if answer_match else ""

    # Extract expected fix
    fix_match = re.search(r'\*\*Expected Fix:\*\*\s*\n```c\n(.+?)```', origin_content, re.DOTALL)
    expected_fix = fix_match.group(1).strip() if fix_match else "/* Fixed implementation */"

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}

Answer Derivation:
The bug is at Line {expected_line}: {expected_reason}
"""

EXPECTED_LINE = "{expected_line}"

REFERENCE_IMPLEMENTATION = \'\'\'
{expected_fix}
\'\'\'

def get_reference_answer() -> str:
    return f"Line {{EXPECTED_LINE}}\\n\\n{{REFERENCE_IMPLEMENTATION}}"

if __name__ == "__main__":
    print(get_reference_answer())
'''


def generate_mcq_input(parsed, origin_content):
    """Generate input.txt for MULTIPLE_CHOICE type questions."""
    # Extract question text
    question_match = re.search(r'\*\*Question:\*\*\s*\n(.+?)(?=\n[A-D]\))', origin_content, re.DOTALL)
    question = question_match.group(1).strip() if question_match else ""

    # Extract options
    options = re.findall(r'^([A-D]\)\s*.+)$', origin_content, re.MULTILINE)
    options_text = '\n'.join(options)

    return f"""# Task: {parsed['title']}

**Type:** MULTIPLE_CHOICE
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

## Question

{question}

{options_text}
"""


def generate_mcq_metadata(parsed, origin_content):
    """Generate metadata.json for MULTIPLE_CHOICE type questions."""
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*([A-D])', origin_content)
    answer = answer_match.group(1) if answer_match else ""

    return {
        "title": parsed['title'].replace('Basic Understanding Question ', ''),
        "type": "MULTIPLE_CHOICE",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "expected_answer": answer
    }


def generate_mcq_evaluation(parsed, origin_content):
    """Generate evaluation.py for MULTIPLE_CHOICE type questions."""
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*([A-D])', origin_content)
    answer = answer_match.group(1) if answer_match else ""

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
"""

import re

EXPECTED_ANSWER = "{answer}"

def extract_letter(response: str) -> str:
    """Extract the MCQ answer letter from response."""
    # Look for patterns like "A)", "Answer: A", "The answer is A"
    patterns = [
        r'\\b([A-D])\\)',
        r'[Aa]nswer[:\\s]+([A-D])',
        r'\\b([A-D])\\b'
    ]
    for pattern in patterns:
        match = re.search(pattern, response)
        if match:
            return match.group(1).upper()
    return ""

def evaluate(response: str) -> dict:
    """Evaluate the MCQ response."""
    parsed = extract_letter(response)
    correct = parsed == EXPECTED_ANSWER
    return {{"score": 1.0 if correct else 0.0, "answer": parsed, "expected": EXPECTED_ANSWER, "correct": correct}}


if __name__ == "__main__":
    test_response = "The answer is {answer}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''


def generate_mcq_ref_answer(parsed, origin_content):
    """Generate ref_answer.py for MULTIPLE_CHOICE type questions."""
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*([A-D])', origin_content)
    answer = answer_match.group(1) if answer_match else ""

    # Extract answer derivation
    derivation_match = re.search(r'\*\*Answer Derivation:\*\*\s*\n(.+?)(?=\n\n|\Z)', origin_content, re.DOTALL)
    derivation = derivation_match.group(1).strip() if derivation_match else ""

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}

Answer Derivation:
{derivation}
"""

EXPECTED_ANSWER = "{answer}"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

if __name__ == "__main__":
    print(get_reference_answer())
'''


def generate_calculation_input(parsed, origin_content):
    """Generate input.txt for CALCULATION type questions."""
    # Extract system code
    code_match = re.search(r'\*\*System Code:\*\*\s*\n```c\n(.+?)```', origin_content, re.DOTALL)
    code = code_match.group(1).strip() if code_match else ""

    # Extract task
    task_match = re.search(r'\*\*Task:\*\*\s*\n(.+?)(?=\n\*\*Expected Answer)', origin_content, re.DOTALL)
    task = task_match.group(1).strip() if task_match else ""

    return f"""# Task: {parsed['title']}

**Type:** CALCULATION
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

## System Code

```c
{code}
```

## Task

{task}
"""


def generate_calculation_metadata(parsed, origin_content):
    """Generate metadata.json for CALCULATION type questions."""
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*(\d+(?:\.\d+)?)', origin_content)
    answer = answer_match.group(1) if answer_match else ""

    return {
        "title": parsed['title'].replace('Performance Modeling Question ', ''),
        "type": "CALCULATION",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "expected_answer": answer
    }


def generate_calculation_evaluation(parsed, origin_content):
    """Generate evaluation.py for CALCULATION type questions."""
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*(\d+(?:\.\d+)?)', origin_content)
    answer = answer_match.group(1) if answer_match else "0"

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
"""

import re

EXPECTED_ANSWER = {answer}

def evaluate(response: str) -> dict:
    """Evaluate the calculation response."""
    # Extract numbers from response
    numbers = re.findall(r"(\\d+(?:\\.\\d+)?)", response)
    if numbers:
        # Take the last number as the answer
        parsed = float(numbers[-1])
        # Allow some tolerance
        tolerance = max(abs(EXPECTED_ANSWER) * 0.1, 1)
        correct = abs(parsed - EXPECTED_ANSWER) <= tolerance
        return {{"score": 1.0 if correct else 0.0, "answer": parsed, "expected": EXPECTED_ANSWER, "correct": correct}}
    return {{"score": 0.0, "error": "No number found in response"}}


if __name__ == "__main__":
    test_response = "The answer is {answer}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''


def generate_calculation_ref_answer(parsed, origin_content):
    """Generate ref_answer.py for CALCULATION type questions."""
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*(\d+(?:\.\d+)?)', origin_content)
    answer = answer_match.group(1) if answer_match else ""

    # Extract answer derivation
    derivation_match = re.search(r'\*\*Answer Derivation:\*\*\s*\n(.+?)(?=\n\n|\Z)', origin_content, re.DOTALL)
    derivation = derivation_match.group(1).strip() if derivation_match else ""

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}

Answer Derivation:
{derivation}
"""

EXPECTED_ANSWER = {answer}

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
'''


def process_category(category):
    """Process all questions in a category."""
    origin_dir = os.path.join(BASE_ORIGIN, category)
    parsed_dir = os.path.join(BASE_PARSED, category)

    if not os.path.exists(origin_dir):
        print(f"Origin directory not found: {origin_dir}")
        return

    # Get all question files
    question_files = sorted([f for f in os.listdir(origin_dir) if f.startswith('question_') and f.endswith('.txt')])

    for qfile in question_files:
        qnum = qfile.replace('question_', '').replace('.txt', '')
        origin_path = os.path.join(origin_dir, qfile)
        parsed_question_dir = os.path.join(parsed_dir, f'question_{qnum}')

        print(f"Processing {category}/question_{qnum}...")

        # Read origin file
        with open(origin_path, 'r') as f:
            origin_content = f.read()

        # Parse origin file
        parsed = parse_origin_file(origin_content, category)

        # Generate files based on category
        if category == 'debugging':
            input_content = generate_debugging_input(parsed, origin_content)
            metadata = generate_debugging_metadata(parsed, origin_content)
            evaluation = generate_debugging_evaluation(parsed, origin_content, qnum)
            ref_answer = generate_debugging_ref_answer(parsed, origin_content)
        elif category == 'basic_understanding':
            input_content = generate_mcq_input(parsed, origin_content)
            metadata = generate_mcq_metadata(parsed, origin_content)
            evaluation = generate_mcq_evaluation(parsed, origin_content)
            ref_answer = generate_mcq_ref_answer(parsed, origin_content)
        elif category == 'performance_modeling':
            input_content = generate_calculation_input(parsed, origin_content)
            metadata = generate_calculation_metadata(parsed, origin_content)
            evaluation = generate_calculation_evaluation(parsed, origin_content)
            ref_answer = generate_calculation_ref_answer(parsed, origin_content)
        else:
            # basic_implementation, new_feature_development, performance_optimizations are IMPLEMENTATION type
            input_content = generate_implementation_input(parsed)
            metadata = generate_implementation_metadata(parsed)
            evaluation = generate_implementation_evaluation(parsed, qnum)
            ref_answer = generate_implementation_ref_answer(parsed)

        # Ensure directories exist
        os.makedirs(os.path.join(parsed_question_dir, 'evaluation'), exist_ok=True)
        os.makedirs(os.path.join(parsed_question_dir, 'ref_answer'), exist_ok=True)

        # Write files
        with open(os.path.join(parsed_question_dir, 'input.txt'), 'w') as f:
            f.write(input_content)

        with open(os.path.join(parsed_question_dir, 'metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)

        with open(os.path.join(parsed_question_dir, 'evaluation', 'evaluation.py'), 'w') as f:
            f.write(evaluation)

        with open(os.path.join(parsed_question_dir, 'ref_answer', 'ref_answer.py'), 'w') as f:
            f.write(ref_answer)

        print(f"  - Generated input.txt, metadata.json, evaluation.py, ref_answer.py")


def main():
    categories = [
        'basic_implementation',
        'debugging',
        'new_feature_development',
        'performance_optimizations',
        'basic_understanding',
        'performance_modeling'
    ]

    for category in categories:
        print(f"\n=== Processing {category} ===")
        process_category(category)

    print("\nDone!")


if __name__ == '__main__':
    main()
