#!/usr/bin/env python3
"""
Script to fix all HDD questions by parsing origin files and generating proper parsed files.
"""

import os
import json
import re

BASE_ORIGIN = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/hard_disk_drives"
BASE_PARSED = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/hard_disk_drives"

def extract_code_block(text, language="c"):
    """Extract code from markdown code blocks."""
    pattern = rf'```{language}\s*(.*?)```'
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
    return matches

def extract_title(text):
    """Extract title from the first line."""
    match = re.search(r'^#[#\s]*(.+?)(?:\n|$)', text, re.MULTILINE)
    if match:
        title = match.group(1).strip()
        # Remove prefixes like "Basic Implementation Question X: "
        title = re.sub(r'^(Basic Implementation|Debugging|New Feature Development|Performance Optimizations?|Performance Modeling|Basic Understanding)\s+Question\s+\d+:\s*', '', title, flags=re.IGNORECASE)
        # Also handle "Template: " prefix
        title = re.sub(r'^Template:\s*', '', title)
        return title
    return "Unknown"

def extract_difficulty(text):
    """Extract difficulty level."""
    match = re.search(r'\*\*Difficulty:\*\*\s*(\w+)', text)
    return match.group(1) if match else "Medium"

def extract_topics(text):
    """Extract topics."""
    match = re.search(r'\*\*Topics:\*\*\s*(.+?)(?:\n|\*\*)', text)
    if match:
        topics = [t.strip() for t in match.group(1).split(',')]
        return topics
    return ["Hard Disk Drive"]

def extract_total_points(text):
    """Extract total points from scoring section."""
    match = re.search(r'Total:\s*(\d+)\s*points?', text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    match = re.search(r'total\s*=\s*(\d+)', text)
    if match:
        return int(match.group(1))
    # For calculation/understanding questions, default to 1
    return 1

def extract_pass_threshold(text):
    """Extract pass threshold."""
    match = re.search(r'Pass threshold:\s*(\d+)/(\d+)', text)
    if match:
        return int(match.group(1))
    return 1

def extract_expected_answer(text):
    """Extract expected answer (for calculation/understanding questions)."""
    match = re.search(r'\*\*Expected Answer:\*\*\s*(.+?)(?:\n|\*\*|$)', text)
    return match.group(1).strip() if match else None

def extract_buggy_line(text):
    """Extract the buggy line number from debugging questions."""
    match = re.search(r'\*\*Expected Answer:\*\*\s*Line\s*(\d+)', text)
    return match.group(1) if match else None

def extract_expected_fix(text):
    """Extract expected fix code from debugging questions."""
    match = re.search(r'\*\*Expected Fix:\*\*\s*```c\s*(.*?)```', text, re.DOTALL)
    return match.group(1).strip() if match else ""

def clean_buggy_code(code):
    """Remove line numbers from buggy code."""
    lines = code.split('\n')
    cleaned = []
    for line in lines:
        # Remove leading line numbers (e.g., "  1  " or " 10  " at start of lines)
        # Pattern: optional spaces, 1-3 digits, 2+ spaces
        cleaned_line = re.sub(r'^\s*\d{1,3}\s{2,}', '', line)
        # Also remove lines that are ONLY line numbers (like "  4" or " 26")
        if re.match(r'^\s*\d{1,3}\s*$', cleaned_line):
            continue  # Skip lines that are only line numbers
        cleaned.append(cleaned_line)
    return '\n'.join(cleaned)

def parse_implementation_question(origin_content):
    """Parse an IMPLEMENTATION type question."""
    title = extract_title(origin_content)
    difficulty = extract_difficulty(origin_content)
    topics = extract_topics(origin_content)
    total_points = extract_total_points(origin_content)
    pass_threshold = extract_pass_threshold(origin_content)

    # First try C code
    code_blocks = extract_code_block(origin_content, "c")
    language = "C"

    # If no C code, try Python
    if not code_blocks:
        code_blocks = extract_code_block(origin_content, "python")
        language = "Python"

    header_code = code_blocks[0] if len(code_blocks) > 0 else ""
    test_harness = code_blocks[-1] if len(code_blocks) > 1 else code_blocks[0] if code_blocks else ""

    # Extract task description
    task_match = re.search(r'\*\*Task:\*\*\s*(.*?)(?:\n```|\*\*)', origin_content, re.DOTALL)
    task_desc = task_match.group(1).strip() if task_match else ""

    return {
        "title": title,
        "difficulty": difficulty,
        "topics": topics,
        "total_points": total_points,
        "pass_threshold": pass_threshold,
        "header_code": header_code,
        "test_harness": test_harness,
        "language": language,
        "task_desc": task_desc
    }

def parse_debugging_question(origin_content):
    """Parse a DEBUGGING type question."""
    title = extract_title(origin_content)
    difficulty = extract_difficulty(origin_content)
    topics = extract_topics(origin_content)

    code_blocks = extract_code_block(origin_content)
    buggy_code = clean_buggy_code(code_blocks[0]) if len(code_blocks) > 0 else ""

    # Get the fix
    expected_fix = extract_expected_fix(origin_content)

    # Get test harness (usually the second code block)
    test_harness = ""
    for i, block in enumerate(code_blocks):
        if 'int main' in block and '__STUDENT_CODE__' in block:
            test_harness = block
            break
    if not test_harness and len(code_blocks) > 1:
        test_harness = code_blocks[-1]

    # Extract buggy line
    buggy_line = extract_buggy_line(origin_content)

    return {
        "title": title,
        "difficulty": difficulty,
        "topics": topics,
        "total_points": 4,  # Standard for debugging
        "pass_threshold": 3,
        "buggy_line": buggy_line,
        "buggy_code": buggy_code,
        "expected_fix": expected_fix,
        "test_harness": test_harness
    }

def parse_calculation_question(origin_content):
    """Parse a CALCULATION type question (performance_modeling/basic_understanding)."""
    title = extract_title(origin_content)
    difficulty = extract_difficulty(origin_content)
    topics = extract_topics(origin_content)
    expected_answer = extract_expected_answer(origin_content)

    # Try to get C code blocks
    code_blocks = extract_code_block(origin_content, "c")
    system_code = code_blocks[0] if code_blocks else ""

    # If no C code, try to extract the question text
    question_text = ""
    if not system_code:
        q_match = re.search(r'\*\*Question:\*\*\s*(.*?)(?:\*\*Expected|\*\*Evaluation)', origin_content, re.DOTALL)
        if q_match:
            question_text = q_match.group(1).strip()

    # Extract derivation
    derivation_match = re.search(r'\*\*Answer Derivation:\*\*\s*(.*?)(?:\n\n|\Z)', origin_content, re.DOTALL)
    derivation = derivation_match.group(1).strip() if derivation_match else ""

    return {
        "title": title,
        "difficulty": difficulty,
        "topics": topics,
        "total_points": 1,
        "pass_threshold": 1,
        "expected_answer": expected_answer,
        "system_code": system_code,
        "question_text": question_text,
        "derivation": derivation
    }

def generate_input_txt_implementation(parsed, origin_content):
    """Generate input.txt for implementation questions."""
    lang = parsed.get('language', 'C')
    lang_lower = lang.lower()
    task_desc = parsed.get('task_desc', '')
    task_section = f"\n{task_desc}\n" if task_desc else ""

    content = f"""# Task: {parsed['title']}

**Language:** {lang}
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}
{task_section}
## Provided Code Structure

```{lang_lower}
{parsed['header_code']}
```

## Your Task

Implement all the functions declared above.

## Test Harness

```{lang_lower}
{parsed['test_harness']}
```

## Scoring

Total {parsed['total_points']} points, Pass threshold {parsed['pass_threshold']}/{parsed['total_points']} ({int(parsed['pass_threshold']/parsed['total_points']*100)}%)
"""
    return content

def generate_input_txt_debugging(parsed, origin_content):
    """Generate input.txt for debugging questions."""
    content = f"""# Task: {parsed['title']}

**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

## Buggy Code

```c
{parsed['buggy_code']}
```

## Part 1 - LINE_IDENTIFICATION

Identify the line number where the bug occurs.

**Buggy Line:** {parsed['buggy_line'] or 'Identify the problematic line'}

## Part 2 - FIX_IMPLEMENTATION

Provide the corrected implementation of the buggy function.

## Test Harness

```c
{parsed['test_harness']}
```

## Scoring

Total {parsed['total_points']} points, Pass threshold {parsed['pass_threshold']}/{parsed['total_points']} ({int(parsed['pass_threshold']/parsed['total_points']*100) if parsed['total_points'] > 0 else 0}%)
"""
    return content

def generate_input_txt_calculation(parsed, origin_content):
    """Generate input.txt for calculation questions."""
    if parsed.get('system_code'):
        code_section = f"""## System Code

```c
{parsed['system_code']}
```

## Task

Analyze the code above and calculate the expected result."""
    else:
        code_section = f"""## Question

{parsed.get('question_text', 'Calculate the expected result.')}"""

    content = f"""# Task: {parsed['title']}

**Language:** C
**Type:** CALCULATION
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

{code_section}

## Expected Answer

{parsed['expected_answer']}

## Scoring

Total {parsed['total_points']} points
"""
    return content

def generate_metadata_implementation(parsed):
    """Generate metadata.json for implementation questions."""
    return {
        "title": parsed['title'],
        "type": "IMPLEMENTATION",
        "language": parsed.get('language', 'C'),
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "total_points": parsed['total_points'],
        "pass_threshold": parsed['pass_threshold']
    }

def generate_metadata_debugging(parsed):
    """Generate metadata.json for debugging questions."""
    return {
        "title": parsed['title'],
        "type": "DEBUGGING",
        "language": "C",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "total_points": parsed['total_points'],
        "pass_threshold": parsed['pass_threshold'],
        "buggy_line": parsed['buggy_line']
    }

def generate_metadata_calculation(parsed):
    """Generate metadata.json for calculation questions."""
    return {
        "title": parsed['title'],
        "type": "CALCULATION",
        "language": "C",
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "total_points": parsed['total_points'],
        "pass_threshold": parsed['pass_threshold'],
        "expected_answer": parsed['expected_answer']
    }

def generate_evaluation_py_implementation(parsed, origin_content):
    """Generate evaluation.py for implementation questions."""
    lang = parsed.get('language', 'C')

    # The test_harness contains the full program with __STUDENT_CODE__ placeholder
    # We need to replace the placeholder with student code
    # Escape backslashes so they're preserved in the generated file
    test_harness_escaped = parsed['test_harness'].replace('\\', '\\\\')

    if lang == 'Python':
        return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
Runs the student's Python code with the test harness.
"""

import re
import sys
from io import StringIO

TEST_HARNESS = \'\'\'
{test_harness_escaped}
\'\'\'

def extract_python_code(response: str) -> str:
    """Extract Python code from markdown code blocks or raw text."""
    pattern = r'```python\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return response

def evaluate(response: str) -> dict:
    """Evaluate the student's Python code implementation."""
    student_code = extract_python_code(response)
    # Replace the placeholder with student code
    full_code = TEST_HARNESS.replace('// === __STUDENT_CODE__ ===', student_code)
    full_code = full_code.replace('# === __STUDENT_CODE__ ===', student_code)

    try:
        # Capture stdout
        old_stdout = sys.stdout
        sys.stdout = StringIO()

        # Execute the code
        exec(full_code, {{}})

        output = sys.stdout.getvalue()
        sys.stdout = old_stdout

        # Parse score from output
        score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            return {{"score": passed / total, "passed": passed, "total": total, "output": output}}
        return {{"score": 0.0, "error": "Could not parse score", "output": output}}
    except Exception as e:
        sys.stdout = old_stdout
        return {{"score": 0.0, "error": str(e)}}


if __name__ == "__main__":
    test_code = "# Test implementation"
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''
    else:
        return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import os
import re

TEST_HARNESS = \'\'\'
{test_harness_escaped}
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
    # Replace the placeholder with student code
    full_code = TEST_HARNESS.replace('// === __STUDENT_CODE__ ===', student_code)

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
    test_code = "// Test implementation"
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

def generate_evaluation_py_debugging(parsed, origin_content):
    """Generate evaluation.py for debugging questions."""
    # Extract header from test harness before main
    test_harness = parsed['test_harness']
    main_idx = test_harness.find('int main')
    header_code = test_harness[:main_idx] if main_idx > 0 else ""
    test_main = test_harness[main_idx:] if main_idx > 0 else test_harness

    buggy_line = parsed['buggy_line'] or '35'

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = \'\'\'
{header_code}
\'\'\'

TEST_HARNESS = \'\'\'
{test_main}
\'\'\'

BUGGY_LINE = "{buggy_line}"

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

def check_line_identification(response: str) -> bool:
    """Check if response correctly identifies the buggy line."""
    response_text = response.lower()
    if re.search(r'line\\s*' + BUGGY_LINE + r'\\b', response_text):
        return True
    if re.search(r'\\b' + BUGGY_LINE + r'\\b', response):
        return True
    return False

def evaluate(response: str) -> dict:
    results = {{"line_correct": False, "code_score": 0.0}}
    results["line_correct"] = check_line_identification(response)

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
            return {{"score": 0.3 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": False, "error": compile_result.stderr}}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                # Line identification: 30%, Compilation: 20%, Tests: 50%
                final_score = (0.3 if results["line_correct"] else 0.0) + 0.2 + (0.5 * code_score)
                return {{"score": final_score, "line_correct": results["line_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}}
            return {{"score": 0.5 if results["line_correct"] else 0.2, "line_correct": results["line_correct"], "compiled": True, "error": "Could not parse score", "output": output}}
        except subprocess.TimeoutExpired:
            return {{"score": 0.3 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            return {{"score": 0.3 if results["line_correct"] else 0.0, "line_correct": results["line_correct"], "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    test_code = "Line " + BUGGY_LINE + "\\n```c\\n// Fixed code\\n```"
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

def generate_evaluation_py_calculation(parsed, origin_content):
    """Generate evaluation.py for calculation questions."""
    expected = parsed['expected_answer'] or "0"
    # Try to extract numeric value
    numeric_match = re.search(r'(\d+(?:\.\d+)?)', expected)
    expected_num = numeric_match.group(1) if numeric_match else "0"

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
"""

import re

EXPECTED_ANSWER = "{expected}"
EXPECTED_NUMERIC = {expected_num}

def evaluate(response: str) -> dict:
    """Evaluate the student's calculation answer."""
    # Extract numbers from response
    numbers = re.findall(r'(\\d+(?:\\.\\d+)?)', response)

    if not numbers:
        return {{"score": 0.0, "error": "No numeric answer found"}}

    # Check if any number is close to expected
    for num_str in numbers:
        try:
            num = float(num_str)
            if abs(num - EXPECTED_NUMERIC) < 0.5:
                return {{"score": 1.0, "answer": num, "expected": EXPECTED_NUMERIC}}
        except ValueError:
            continue

    # Check the last number (most likely to be the final answer)
    try:
        last_num = float(numbers[-1])
        if abs(last_num - EXPECTED_NUMERIC) < 0.5:
            return {{"score": 1.0, "answer": last_num, "expected": EXPECTED_NUMERIC}}
    except ValueError:
        pass

    return {{"score": 0.0, "parsed_numbers": numbers, "expected": EXPECTED_NUMERIC}}


if __name__ == "__main__":
    test_response = f"The answer is {{EXPECTED_NUMERIC}}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

def generate_ref_answer_py_implementation(parsed):
    """Generate ref_answer.py for implementation questions."""
    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

REFERENCE_IMPLEMENTATION = \'\'\'
// Reference implementation to be filled in
// This is a placeholder - the actual implementation should be added
\'\'\'

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


if __name__ == "__main__":
    print(get_reference_answer())
'''

def generate_ref_answer_py_debugging(parsed):
    """Generate ref_answer.py for debugging questions."""
    fix = parsed['expected_fix'] or '// Fixed code to be added'
    line = parsed['buggy_line'] or 'Unknown'

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

BUGGY_LINE = "{line}"

REFERENCE_IMPLEMENTATION = \'\'\'
{fix}
\'\'\'

def get_reference_answer() -> str:
    return f"Buggy Line: {{BUGGY_LINE}}\\n\\n{{REFERENCE_IMPLEMENTATION}}"

if __name__ == "__main__":
    print(get_reference_answer())
'''

def generate_ref_answer_py_calculation(parsed):
    """Generate ref_answer.py for calculation questions."""
    expected = parsed['expected_answer'] or "Unknown"
    derivation = parsed['derivation'] or ""

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

EXPECTED_ANSWER = "{expected}"

DERIVATION = \'\'\'
{derivation}
\'\'\'

def get_reference_answer() -> str:
    return f"Answer: {{EXPECTED_ANSWER}}\\n\\nDerivation:\\n{{DERIVATION}}"

if __name__ == "__main__":
    print(get_reference_answer())
'''

def process_category(category, question_type="implementation"):
    """Process all questions in a category."""
    origin_dir = os.path.join(BASE_ORIGIN, category)
    parsed_dir = os.path.join(BASE_PARSED, category)

    if not os.path.exists(origin_dir):
        print(f"Origin directory not found: {origin_dir}")
        return

    question_files = sorted([f for f in os.listdir(origin_dir) if f.startswith('question_') and f.endswith('.txt')])

    for qfile in question_files:
        qnum = qfile.replace('question_', '').replace('.txt', '')
        origin_path = os.path.join(origin_dir, qfile)
        parsed_qdir = os.path.join(parsed_dir, f'question_{qnum}')

        print(f"Processing {category}/question_{qnum}...")

        with open(origin_path, 'r') as f:
            origin_content = f.read()

        os.makedirs(parsed_qdir, exist_ok=True)
        os.makedirs(os.path.join(parsed_qdir, 'evaluation'), exist_ok=True)
        os.makedirs(os.path.join(parsed_qdir, 'ref_answer'), exist_ok=True)

        if question_type == "debugging":
            parsed = parse_debugging_question(origin_content)
            input_txt = generate_input_txt_debugging(parsed, origin_content)
            metadata = generate_metadata_debugging(parsed)
            eval_py = generate_evaluation_py_debugging(parsed, origin_content)
            ref_py = generate_ref_answer_py_debugging(parsed)
        elif question_type == "calculation":
            parsed = parse_calculation_question(origin_content)
            input_txt = generate_input_txt_calculation(parsed, origin_content)
            metadata = generate_metadata_calculation(parsed)
            eval_py = generate_evaluation_py_calculation(parsed, origin_content)
            ref_py = generate_ref_answer_py_calculation(parsed)
        else:
            parsed = parse_implementation_question(origin_content)
            input_txt = generate_input_txt_implementation(parsed, origin_content)
            metadata = generate_metadata_implementation(parsed)
            eval_py = generate_evaluation_py_implementation(parsed, origin_content)
            ref_py = generate_ref_answer_py_implementation(parsed)

        with open(os.path.join(parsed_qdir, 'input.txt'), 'w') as f:
            f.write(input_txt)

        with open(os.path.join(parsed_qdir, 'metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)

        with open(os.path.join(parsed_qdir, 'evaluation', 'evaluation.py'), 'w') as f:
            f.write(eval_py)

        with open(os.path.join(parsed_qdir, 'ref_answer', 'ref_answer.py'), 'w') as f:
            f.write(ref_py)

        # Create output_structure.py for all question types
        if question_type == "calculation":
            output_structure = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str
'''
        elif question_type == "debugging":
            output_structure = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    buggy_line: int
    code: str
'''
        else:
            output_structure = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    code: str
'''
        with open(os.path.join(parsed_qdir, 'output_structure.py'), 'w') as f:
            f.write(output_structure)

        print(f"  Created files for {category}/question_{qnum}")

def main():
    """Main function to process all categories."""
    # Implementation categories
    for category in ['basic_implementation', 'new_feature_development', 'performance_optimizations']:
        print(f"\n=== Processing {category} ===")
        process_category(category, question_type="implementation")

    # Debugging category
    print(f"\n=== Processing debugging ===")
    process_category('debugging', question_type="debugging")

    # Calculation categories
    for category in ['performance_modeling', 'basic_understanding']:
        print(f"\n=== Processing {category} ===")
        process_category(category, question_type="calculation")

    print("\nDone!")

if __name__ == "__main__":
    main()
