#!/usr/bin/env python3
"""
Fix all flash_ssd questions - convert from origin format to proper parsed format.
"""

import os
import re
import json

ORIGIN_BASE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/flash_ssd"
PARSED_BASE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/flash_ssd"


def extract_test_harness(content):
    """Extract test harness code from origin file."""
    match = re.search(r'\*\*Test Harness:\*\*\s*```c\s*(.*?)```', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def extract_header_code(content):
    """Extract header/structure code from origin file."""
    # Look for first code block (the structure definitions)
    match = re.search(r'```c\s*(.*?)```', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def extract_scoring(content):
    """Extract scoring info from origin file."""
    total_match = re.search(r'Total:\s*(\d+)\s*points?', content)
    total = int(total_match.group(1)) if total_match else 5

    threshold_match = re.search(r'Pass threshold:\s*(\d+)/(\d+)', content)
    if threshold_match:
        threshold = int(threshold_match.group(1))
    else:
        threshold = int(total * 0.75)

    return total, threshold


def extract_title(content):
    """Extract title from origin file."""
    match = re.search(r'^#\s*(.+)$', content, re.MULTILINE)
    if match:
        return match.group(1).strip()
    return "Unknown"


def extract_difficulty(content):
    """Extract difficulty from origin file."""
    match = re.search(r'\*\*Difficulty:\*\*\s*(\w+)', content)
    if match:
        return match.group(1).strip()
    return "Medium"


def extract_topics(content):
    """Extract topics from origin file."""
    match = re.search(r'\*\*Topics:\*\*\s*(.+)', content)
    if match:
        topics_str = match.group(1).strip()
        return [t.strip() for t in topics_str.split(',')]
    return ["Flash SSD"]


def extract_buggy_code(content):
    """Extract buggy code for debugging questions."""
    match = re.search(r'\*\*Buggy Code:\*\*\s*```c\s*(.*?)```', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def extract_expected_line(content):
    """Extract expected buggy line for debugging questions."""
    match = re.search(r'\*\*Expected Answer:\*\*\s*Line\s*(\d+)', content)
    if match:
        return match.group(1)
    # Try alternative format
    match = re.search(r'Which line contains the bug.*?Line\s*(\d+)', content, re.DOTALL)
    if match:
        return match.group(1)
    return None


def extract_expected_fix(content):
    """Extract expected fix for debugging questions."""
    match = re.search(r'\*\*Expected Fix:\*\*\s*```c\s*(.*?)```', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def create_implementation_files(question_dir, origin_content):
    """Create files for IMPLEMENTATION type questions."""
    title = extract_title(origin_content)
    difficulty = extract_difficulty(origin_content)
    topics = extract_topics(origin_content)
    header_code = extract_header_code(origin_content)
    test_harness = extract_test_harness(origin_content)
    total, threshold = extract_scoring(origin_content)

    # Extract task description
    task_match = re.search(r'\*\*Task:\*\*\s*(.+?)```c', origin_content, re.DOTALL)
    task_desc = task_match.group(1).strip() if task_match else "Implement the required functions."

    # Create input.txt
    input_content = f"""# Task: {title}

**Language:** C
**Difficulty:** {difficulty}
**Topics:** {', '.join(topics)}

{task_desc}

## Provided Code Structure

```c
{header_code}
```

## Your Task

Implement the functions declared above.

## Test Harness

```c
{test_harness}
```

## Scoring

Total {total} points, Pass threshold {threshold}/{total} ({int(threshold/total*100)}%)
"""

    with open(os.path.join(question_dir, 'input.txt'), 'w') as f:
        f.write(input_content)

    # Create metadata.json
    metadata = {
        "title": title,
        "type": "IMPLEMENTATION",
        "language": "C",
        "difficulty": difficulty,
        "topics": topics,
        "total_points": total,
        "pass_threshold": threshold
    }

    with open(os.path.join(question_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    # Create evaluation.py
    # Extract header from test harness (everything before __STUDENT_CODE__)
    harness_parts = test_harness.split('__STUDENT_CODE__')
    if len(harness_parts) == 2:
        harness_header = harness_parts[0].strip()
        harness_main = harness_parts[1].strip()
    else:
        harness_header = header_code
        harness_main = test_harness

    evaluation_content = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = \'\'\'
{harness_header}
\'\'\'

TEST_HARNESS = \'\'\'
{harness_main}
\'\'\'

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    # Try to find code in ```c ... ``` blocks
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)

    # Try to find code in ``` ... ``` blocks
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)

    # Return raw response if no code blocks found
    return response

def evaluate(response: str) -> dict:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response)

    # Combine all code
    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        # Write source file
        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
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

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score from output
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
    # Test with a sample implementation
    test_code = \'\'\'
    // Sample implementation placeholder
    \'\'\'
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

    os.makedirs(os.path.join(question_dir, 'evaluation'), exist_ok=True)
    with open(os.path.join(question_dir, 'evaluation', 'evaluation.py'), 'w') as f:
        f.write(evaluation_content)

    # Create ref_answer.py with a placeholder
    ref_answer_content = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}
"""

REFERENCE_IMPLEMENTATION = \'\'\'
// Reference implementation to be added
\'\'\'

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


if __name__ == "__main__":
    print(get_reference_answer())
'''

    os.makedirs(os.path.join(question_dir, 'ref_answer'), exist_ok=True)
    with open(os.path.join(question_dir, 'ref_answer', 'ref_answer.py'), 'w') as f:
        f.write(ref_answer_content)

    print(f"  Created implementation files for: {title}")


def create_debugging_files(question_dir, origin_content):
    """Create files for DEBUGGING type questions."""
    title = extract_title(origin_content)
    difficulty = extract_difficulty(origin_content)
    topics = extract_topics(origin_content)
    buggy_code = extract_buggy_code(origin_content)
    test_harness = extract_test_harness(origin_content)
    expected_line = extract_expected_line(origin_content)
    expected_fix = extract_expected_fix(origin_content)
    total, threshold = extract_scoring(origin_content)

    # Extract context
    context_match = re.search(r'\*\*Context:\*\*\s*(.+?)(?:\*\*Buggy Code|\*\*Bug)', origin_content, re.DOTALL)
    context = context_match.group(1).strip() if context_match else ""

    # Create MCQ options from content
    mcq_options = []
    mcq_answer = "A"

    # Try to find MCQ in content
    mcq_match = re.search(r'(A\).*?)\n(B\).*?)\n(C\).*?)\n(D\).*?)(?:\n|$)', origin_content, re.DOTALL)
    if mcq_match:
        mcq_options = [mcq_match.group(i).strip() for i in range(1, 5)]
        # Find answer
        answer_match = re.search(r'\*\*Expected Answer:\*\*\s*([A-D])', origin_content)
        if answer_match:
            mcq_answer = answer_match.group(1)
    else:
        # Create generic MCQ about the bug
        mcq_options = [
            "A) Memory leak in the implementation",
            "B) Missing synchronization or data persistence",
            "C) Incorrect calculation or index",
            "D) Missing boundary check"
        ]
        mcq_answer = "B"  # Default

    # Create input.txt
    input_content = f"""# Task: {title}

**Language:** C
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** {difficulty}
**Topics:** {', '.join(topics)}

## Context

{context}

## Buggy Code

```c
{buggy_code if buggy_code else "// Code not found"}
```

## Part 1 - LINE_IDENTIFICATION

Identify the line number where the bug occurs and explain why.

What is the critical issue?

{chr(10).join(mcq_options)}

**Expected Answer:** {mcq_answer}

## Part 2 - FIX_IMPLEMENTATION

Provide the corrected implementation.

## Test Harness

```c
{test_harness if test_harness else "// Test harness not found"}
```

## Scoring

Total {total} points, Pass threshold {threshold}/{total} ({int(threshold/total*100)}%)
"""

    with open(os.path.join(question_dir, 'input.txt'), 'w') as f:
        f.write(input_content)

    # Create metadata.json
    metadata = {
        "title": title,
        "type": "DEBUGGING",
        "language": "C",
        "difficulty": difficulty,
        "topics": topics,
        "total_points": total,
        "pass_threshold": threshold,
        "mcq_answer": mcq_answer,
        "buggy_line": expected_line if expected_line else "unknown"
    }

    with open(os.path.join(question_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    # Create evaluation.py
    harness_parts = test_harness.split('__STUDENT_CODE__') if test_harness else ["", ""]
    if len(harness_parts) == 2:
        harness_header = harness_parts[0].strip()
        harness_main = harness_parts[1].strip()
    else:
        harness_header = ""
        harness_main = test_harness if test_harness else ""

    evaluation_content = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = \'\'\'
{harness_header}
\'\'\'

TEST_HARNESS = \'\'\'
{harness_main}
\'\'\'

MCQ_ANSWER = "{mcq_answer}"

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

def check_mcq_answer(response: str) -> bool:
    """Check if response contains the correct MCQ answer."""
    response_upper = response.upper()
    # Look for explicit answer indication
    if re.search(r'\\b' + MCQ_ANSWER + r'\\b', response_upper):
        return True
    return False

def evaluate(response: str) -> dict:
    results = {{"mcq_correct": False, "code_score": 0.0}}

    # Check MCQ answer
    results["mcq_correct"] = check_mcq_answer(response)

    # Check code implementation
    student_code = extract_c_code(response)
    if not student_code.strip():
        return {{"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}}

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
            return {{"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                # Combined score: MCQ worth 0.5, code worth 0.5
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                return {{"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}}
            return {{"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}}
        except subprocess.TimeoutExpired:
            return {{"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            return {{"score": 0.5 if results["mcq_correct"] else 0.0, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    test_code = \'\'\'
    Answer: {mcq_answer}

    ```c
    // Fixed implementation placeholder
    ```
    \'\'\'
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

    os.makedirs(os.path.join(question_dir, 'evaluation'), exist_ok=True)
    with open(os.path.join(question_dir, 'evaluation', 'evaluation.py'), 'w') as f:
        f.write(evaluation_content)

    # Create ref_answer.py
    ref_answer_content = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}

Answer Derivation:
{context}
"""

MCQ_ANSWER = "{mcq_answer}"

REFERENCE_IMPLEMENTATION = \'\'\'
{expected_fix if expected_fix else "// Reference fix to be added"}
\'\'\'

def get_reference_answer() -> str:
    return f"MCQ Answer: {{MCQ_ANSWER}}\\n\\n{{REFERENCE_IMPLEMENTATION}}"

if __name__ == "__main__":
    print(get_reference_answer())
'''

    os.makedirs(os.path.join(question_dir, 'ref_answer'), exist_ok=True)
    with open(os.path.join(question_dir, 'ref_answer', 'ref_answer.py'), 'w') as f:
        f.write(ref_answer_content)

    print(f"  Created debugging files for: {title}")


def create_mcq_files(question_dir, origin_content):
    """Create files for MULTIPLE_CHOICE type questions (basic_understanding)."""
    title = extract_title(origin_content)

    # Extract difficulty
    diff_match = re.search(r'# Difficulty:\s*(\w+)', origin_content)
    difficulty = diff_match.group(1).strip() if diff_match else "Medium"

    # Extract topic
    topic_match = re.search(r'# Topic:\s*(.+)', origin_content)
    topic = topic_match.group(1).strip() if topic_match else "Flash SSD"

    # Extract question
    question_match = re.search(r'## Question:\s*(.+?)(?=\nA\))', origin_content, re.DOTALL)
    question_text = question_match.group(1).strip() if question_match else ""

    # Extract options - each option ends at the next option or at ## Expected
    options = []
    options_section = re.search(r'(A\).+?)(?=\n## Expected)', origin_content, re.DOTALL)
    if options_section:
        options_text = options_section.group(1)
        # Split by option letters at start of line
        opt_matches = re.findall(r'^([A-D]\).+?)(?=\n[A-D]\)|$)', options_text, re.MULTILINE | re.DOTALL)
        options = [opt.strip() for opt in opt_matches]

    # Extract expected answer
    answer_match = re.search(r'## Expected Answer:\s*([A-D])', origin_content)
    expected_answer = answer_match.group(1) if answer_match else "A"

    # Extract answer derivation
    derivation_match = re.search(r'## Answer Derivation:\s*(.+?)(?:## Evaluation|$)', origin_content, re.DOTALL)
    derivation = derivation_match.group(1).strip() if derivation_match else ""

    # Create input.txt
    input_content = f"""# Task: {title}

**Type:** MULTIPLE_CHOICE
**Difficulty:** {difficulty}
**Topics:** {topic}

## Question

{question_text}

{chr(10).join(options)}

## Instructions

Select the correct answer (A, B, C, or D) and provide a brief explanation.
"""

    with open(os.path.join(question_dir, 'input.txt'), 'w') as f:
        f.write(input_content)

    # Create metadata.json
    metadata = {
        "title": title,
        "type": "MULTIPLE_CHOICE",
        "difficulty": difficulty,
        "topics": [topic],
        "expected_answer": expected_answer
    }

    with open(os.path.join(question_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    # Create evaluation.py
    evaluation_content = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""

import re

EXPECTED_ANSWER = "{expected_answer}"

def extract_letter(response: str) -> str:
    """Extract the answer letter from response."""
    # Look for patterns like "A)", "A.", "Answer: A", etc.
    patterns = [
        r'\\b([A-D])\\)',
        r'\\b([A-D])\\.',
        r'[Aa]nswer[:\\s]+([A-D])',
        r'^\\s*([A-D])\\s*$',
        r'\\b([A-D])\\b'
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.MULTILINE)
        if match:
            return match.group(1).upper()
    return ""

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    parsed = extract_letter(response)
    correct = parsed == EXPECTED_ANSWER
    return {{
        "score": 1.0 if correct else 0.0,
        "parsed_answer": parsed,
        "expected_answer": EXPECTED_ANSWER,
        "correct": correct
    }}


if __name__ == "__main__":
    test_response = "{expected_answer}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

    os.makedirs(os.path.join(question_dir, 'evaluation'), exist_ok=True)
    with open(os.path.join(question_dir, 'evaluation', 'evaluation.py'), 'w') as f:
        f.write(evaluation_content)

    # Create ref_answer.py
    ref_answer_content = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}

Answer Derivation:
{derivation}
"""

EXPECTED_ANSWER = "{expected_answer}"

def get_reference_answer() -> str:
    return f"Answer: {{EXPECTED_ANSWER}}"

if __name__ == "__main__":
    print(get_reference_answer())
'''

    os.makedirs(os.path.join(question_dir, 'ref_answer'), exist_ok=True)
    with open(os.path.join(question_dir, 'ref_answer', 'ref_answer.py'), 'w') as f:
        f.write(ref_answer_content)

    print(f"  Created MCQ files for: {title}")


def create_calculation_files(question_dir, origin_content):
    """Create files for CALCULATION type questions (performance_modeling)."""
    title = extract_title(origin_content)
    difficulty = extract_difficulty(origin_content)
    topics = extract_topics(origin_content)

    # Extract system code
    code_match = re.search(r'\*\*System Code:\*\*\s*```c\s*(.*?)```', origin_content, re.DOTALL)
    system_code = code_match.group(1).strip() if code_match else ""

    # Extract task
    task_match = re.search(r'\*\*Task:\*\*\s*(.+?)(?:\*\*Expected Answer|\*\*Evaluation)', origin_content, re.DOTALL)
    task = task_match.group(1).strip() if task_match else ""

    # Extract expected answer
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*(.+?)(?:\n\n|\*\*)', origin_content)
    expected_answer = answer_match.group(1).strip() if answer_match else ""

    # Extract numeric value
    numeric_match = re.search(r'(\d+(?:\.\d+)?)', expected_answer)
    expected_value = numeric_match.group(1) if numeric_match else "0"

    # Extract answer derivation
    derivation_match = re.search(r'\*\*Answer Derivation:\*\*\s*(.+?)$', origin_content, re.DOTALL)
    derivation = derivation_match.group(1).strip() if derivation_match else ""

    # Create input.txt
    input_content = f"""# Task: {title}

**Type:** CALCULATION
**Difficulty:** {difficulty}
**Topics:** {', '.join(topics)}

## System Code

```c
{system_code}
```

## Task

{task}

## Instructions

Analyze the code and provide the numerical answer with your calculation.
"""

    with open(os.path.join(question_dir, 'input.txt'), 'w') as f:
        f.write(input_content)

    # Create metadata.json
    metadata = {
        "title": title,
        "type": "CALCULATION",
        "difficulty": difficulty,
        "topics": topics,
        "expected_answer": expected_answer
    }

    with open(os.path.join(question_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    # Create evaluation.py
    evaluation_content = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""

import re

EXPECTED_VALUE = {expected_value}
TOLERANCE = 0.1  # 10% tolerance for floating point

def extract_number(response: str) -> float:
    """Extract the numerical answer from response."""
    # Look for numbers in the response
    numbers = re.findall(r'(\\d+(?:\\.\\d+)?)', response)
    if numbers:
        # Return the last number (usually the final answer)
        return float(numbers[-1])
    return 0.0

def evaluate(response: str) -> dict:
    """Evaluate the student's calculation."""
    parsed = extract_number(response)

    # Check if within tolerance
    if EXPECTED_VALUE == 0:
        correct = parsed == 0
    else:
        relative_error = abs(parsed - EXPECTED_VALUE) / abs(EXPECTED_VALUE)
        correct = relative_error <= TOLERANCE

    return {{
        "score": 1.0 if correct else 0.0,
        "parsed_answer": parsed,
        "expected_answer": EXPECTED_VALUE,
        "correct": correct
    }}


if __name__ == "__main__":
    test_response = "{expected_answer}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

    os.makedirs(os.path.join(question_dir, 'evaluation'), exist_ok=True)
    with open(os.path.join(question_dir, 'evaluation', 'evaluation.py'), 'w') as f:
        f.write(evaluation_content)

    # Create ref_answer.py
    ref_answer_content = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}

Answer Derivation:
{derivation}
"""

EXPECTED_ANSWER = "{expected_answer}"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

if __name__ == "__main__":
    print(get_reference_answer())
'''

    os.makedirs(os.path.join(question_dir, 'ref_answer'), exist_ok=True)
    with open(os.path.join(question_dir, 'ref_answer', 'ref_answer.py'), 'w') as f:
        f.write(ref_answer_content)

    print(f"  Created calculation files for: {title}")


def process_category(category):
    """Process all questions in a category."""
    origin_dir = os.path.join(ORIGIN_BASE, category)
    parsed_dir = os.path.join(PARSED_BASE, category)

    if not os.path.exists(origin_dir):
        print(f"Origin directory not found: {origin_dir}")
        return

    # Get all question files
    question_files = sorted([f for f in os.listdir(origin_dir) if f.startswith('question_') and f.endswith('.txt')])

    print(f"\nProcessing {category}: {len(question_files)} questions")

    for qf in question_files:
        question_num = qf.replace('question_', '').replace('.txt', '')
        question_dir = os.path.join(parsed_dir, f'question_{question_num}')
        origin_file = os.path.join(origin_dir, qf)

        # Read origin content
        with open(origin_file, 'r') as f:
            origin_content = f.read()

        # Create directories
        os.makedirs(os.path.join(question_dir, 'evaluation'), exist_ok=True)
        os.makedirs(os.path.join(question_dir, 'ref_answer'), exist_ok=True)

        # Determine type and create files
        if category == 'debugging':
            create_debugging_files(question_dir, origin_content)
        elif category == 'basic_understanding':
            create_mcq_files(question_dir, origin_content)
        elif category == 'performance_modeling':
            create_calculation_files(question_dir, origin_content)
        else:
            create_implementation_files(question_dir, origin_content)


def main():
    # Process implementation categories
    for category in ['basic_implementation', 'new_feature_development', 'performance_optimizations']:
        process_category(category)

    # Process debugging category
    process_category('debugging')

    # Process MCQ and calculation categories
    process_category('basic_understanding')
    process_category('performance_modeling')

    print("\nDone processing flash_ssd questions!")


if __name__ == "__main__":
    main()
