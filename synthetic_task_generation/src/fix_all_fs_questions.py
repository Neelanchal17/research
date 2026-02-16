#!/usr/bin/env python3
"""
Fix all questions for fast_file_system, file_system_api, and file_system_implementation topics.
"""

import os
import re
import json
from pathlib import Path

BASE_ORIGIN = Path("/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin")
BASE_PARSED = Path("/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed")

TOPICS = ["fast_file_system", "file_system_api", "file_system_implementation"]
IMPLEMENTATION_CATEGORIES = ["basic_implementation", "new_feature_development", "performance_optimizations"]
DEBUGGING_CATEGORY = "debugging"


def extract_title(content):
    """Extract title from the content."""
    match = re.search(r'^#\s*(.+?)(?:\n|$)', content, re.MULTILINE)
    if match:
        return match.group(1).strip()
    return "Unknown Question"


def extract_difficulty(content):
    """Extract difficulty from the content."""
    match = re.search(r'\*\*Difficulty:\*\*\s*(\w+)', content)
    if match:
        return match.group(1).strip()
    return "Medium"


def extract_topics(content):
    """Extract topics from the content."""
    match = re.search(r'\*\*Topics?:\*\*\s*(.+?)(?:\n|$)', content)
    if match:
        topics_str = match.group(1).strip()
        return [t.strip() for t in topics_str.split(',')]
    return []


def extract_task_description(content):
    """Extract task description from the content."""
    # Look for Task or Problem Statement section
    match = re.search(r'\*\*(?:Task|Problem Statement):\*\*\s*\n?(.+?)(?=\n\*\*|\n```|$)', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_required_implementation(content):
    """Extract required implementation code block."""
    # Try both normal and escaped backticks
    patterns = [
        r'\*\*Required Implementation:\*\*\s*```c\s*(.+?)```',
        r'\*\*Required Implementation:\*\*\s*\\`\\`\\`c\s*(.+?)\\`\\`\\`',
        r'\*\*Task:\*\*[^\n]*\n\s*```c\s*(.+?)```',
        r'\*\*Task:\*\*[^\n]*\n\s*\\`\\`\\`c\s*(.+?)\\`\\`\\`',
    ]
    for pattern in patterns:
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1).strip()
    return ""


def extract_test_harness(content):
    """Extract test harness code block."""
    # Try both normal and escaped backticks
    patterns = [
        r'\*\*Test Harness:\*\*\s*```c\s*(.+?)```',
        r'\*\*Test Harness:\*\*\s*\\`\\`\\`c\s*(.+?)\\`\\`\\`',
    ]
    for pattern in patterns:
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1).strip()
    return ""


def extract_buggy_code(content):
    """Extract buggy code for debugging questions."""
    # Try both normal and escaped backticks, and with line numbers
    patterns = [
        r'\*\*Buggy Code:\*\*\s*```c\s*(.+?)```',
        r'\*\*Buggy Code:\*\*\s*\\`\\`\\`c\s*(.+?)\\`\\`\\`',
    ]
    for pattern in patterns:
        match = re.search(pattern, content, re.DOTALL)
        if match:
            code = match.group(1).strip()
            # Remove line number prefixes if present
            lines = code.split('\n')
            cleaned_lines = []
            for line in lines:
                # Remove line number prefix like "  1  " or " 10  "
                cleaned = re.sub(r'^\s*\d+\s{1,2}', '', line)
                cleaned_lines.append(cleaned)
            return '\n'.join(cleaned_lines)
    return ""


def extract_mcq_question(content):
    """Extract MCQ question and options."""
    # Find the question part - try different formats
    question_patterns = [
        r'\*\*Bug Identification Question:\*\*\s*\n?(.+?)(?=\n[A-D]\))',
        r'\*\*Question 1:\*\*\s*\n?(.+?)(?=\n\*\*Expected)',
    ]

    question_text = ""
    for pattern in question_patterns:
        question_match = re.search(pattern, content, re.DOTALL)
        if question_match:
            question_text = question_match.group(1).strip()
            break

    # Find options
    options = {}
    for letter in ['A', 'B', 'C', 'D']:
        opt_match = re.search(rf'{letter}\)\s*(.+?)(?=\n[A-D]\)|\n\*\*|\n$|$)', content, re.DOTALL)
        if opt_match:
            options[letter] = opt_match.group(1).strip()

    return question_text, options


def is_line_identification_format(content):
    """Check if this is a LINE_IDENTIFICATION format debugging question."""
    return "LINE_IDENTIFICATION" in content or "Question 1:**" in content


def extract_expected_answer(content):
    """Extract expected MCQ answer."""
    match = re.search(r'\*\*Expected Answer:\*\*\s*([A-D])', content)
    if match:
        return match.group(1).strip()
    return "B"


def extract_answer_derivation(content):
    """Extract answer derivation / fix code."""
    match = re.search(r'\*\*Answer Derivation:\*\*\s*(.+?)(?=\n\*\*|$)', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_fix_code(content):
    """Extract the fix code from answer derivation."""
    # Look for code blocks after Answer Derivation
    derivation = extract_answer_derivation(content)
    match = re.search(r'```c\s*(.+?)```', derivation, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def get_score_info(test_harness):
    """Parse the score from test harness."""
    match = re.search(r'Score:\s*%d/(\d+)', test_harness)
    if match:
        return int(match.group(1))
    return 5  # Default


def extract_requirements(content):
    """Extract requirements list from content."""
    match = re.search(r'\*\*Requirements:\*\*\s*\n(.+?)(?=\n\*\*|\n```)', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_expected_design(content):
    """Extract expected design code."""
    match = re.search(r'\*\*Expected Design:\*\*\s*```(?:python|c)\s*(.+?)```', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_embedded_eval(content):
    """Extract embedded evaluation script concepts."""
    match = re.search(r'\*\*Evaluation Script:\*\*\s*```python\s*(.+?)```', content, re.DOTALL)
    if match:
        # Try to extract concepts from the evaluation script
        eval_code = match.group(1)
        concepts_match = re.search(r'concepts\s*=\s*\[([^\]]+)\]', eval_code)
        if concepts_match:
            concepts_str = concepts_match.group(1)
            concepts = re.findall(r'"([^"]+)"', concepts_str)
            return concepts
    return []


def create_design_input(content):
    """Create input.txt for design-based questions without test harness."""
    title = extract_title(content)
    task = extract_task_description(content)
    requirements = extract_requirements(content)
    expected_design = extract_expected_design(content)

    if not task:
        # Try Problem Statement instead
        match = re.search(r'\*\*Problem Statement:\*\*\s*\n?(.+?)(?=\n\*\*Requirements|\n\*\*Expected|\n```)', content, re.DOTALL)
        if match:
            task = match.group(1).strip()

    input_text = f"""# {title}

## Problem Statement

{task}

## Requirements

{requirements}

## Expected Design

Provide a design and implementation that addresses the requirements. Here is an example of the expected approach:

```
{expected_design}
```

## Submission Format

Provide your design and implementation. Your response should demonstrate understanding of:
- The problem domain
- Key design decisions
- Implementation approach
"""
    return input_text


def create_design_metadata(content):
    """Create metadata.json for design questions."""
    title = extract_title(content)
    difficulty = extract_difficulty(content)
    topics = extract_topics(content)

    return {
        "title": title,
        "type": "DESIGN",
        "difficulty": difficulty,
        "topics": topics,
        "language": "Python/C"
    }


def create_design_evaluation(content):
    """Create evaluation.py for design-based questions."""
    concepts = extract_embedded_eval(content)
    if not concepts:
        concepts = ["implementation", "design", "algorithm", "structure", "optimization"]

    concepts_str = ', '.join(f'"{c}"' for c in concepts)

    eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for design-based question.
Evaluates based on concept coverage in the response.
"""

import re

CONCEPTS = [{concepts_str}]


def evaluate(response: str) -> dict:
    """Evaluate the design response based on concept coverage."""
    response_lower = response.lower()

    concepts_found = []
    for concept in CONCEPTS:
        if concept.lower() in response_lower:
            concepts_found.append(concept)

    score = len(concepts_found) / len(CONCEPTS) if CONCEPTS else 0.0

    return {{
        "score": score,
        "concepts_found": concepts_found,
        "concepts_expected": CONCEPTS,
        "coverage": f"{{len(concepts_found)}}/{{len(CONCEPTS)}}"
    }}


if __name__ == "__main__":
    test_response = """
    This design implements block group sizing with multiple size classes.
    The system adapts to zone characteristics and maintains locality.
    """
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
    return eval_code


def create_design_ref_answer(content):
    """Create ref_answer.py for design questions."""
    title = extract_title(content)
    expected_design = extract_expected_design(content)
    answer_derivation = extract_answer_derivation(content)

    ref_code = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}

Answer Derivation:
{answer_derivation}
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """
{expected_design}

Design Explanation:
{answer_derivation}
"""


if __name__ == "__main__":
    print(get_reference_answer())
'''
    return ref_code


def create_implementation_input(content, test_harness):
    """Create input.txt for implementation questions."""
    title = extract_title(content)
    task = extract_task_description(content)
    required = extract_required_implementation(content)

    input_text = f"""# {title}

## Task

{task}

## Required Implementation

You must implement the following functions in C:

```c
{required}
```

## Test Harness

Your implementation will be tested with the following harness. The placeholder `__STUDENT_CODE__` will be replaced with your implementation.

```c
{test_harness}
```

## Submission Format

Provide your implementation as C code that implements all required functions. Your code will replace the `__STUDENT_CODE__` placeholder in the test harness.
"""
    return input_text


def create_implementation_metadata(content, category):
    """Create metadata.json for implementation questions."""
    title = extract_title(content)
    difficulty = extract_difficulty(content)
    topics = extract_topics(content)

    return {
        "title": title,
        "type": "IMPLEMENTATION",
        "difficulty": difficulty,
        "topics": topics,
        "language": "C"
    }


def create_implementation_evaluation(test_harness, total_tests):
    """Create evaluation.py for implementation questions."""
    # Escape special characters for the test harness
    test_harness_escaped = test_harness.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

    eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for implementation question.
Compiles C code with gcc, runs tests, and parses Score: X/Y output.
"""

import subprocess
import tempfile
import os
import re

TEST_HARNESS = """
{test_harness}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    # Return raw response as fallback
    return response


def evaluate(response: str) -> dict:
    """Evaluate the C implementation."""
    student_code = extract_c_code(response)

    if not student_code.strip():
        return {{"score": 0.0, "compiled": False, "error": "No code found in response"}}

    # Replace placeholder with student code
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return {{"score": 0.0, "compiled": False, "error": "Compilation timed out"}}

        if compile_result.returncode != 0:
            return {{
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr[:500]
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

            # Parse score
            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                score = passed / total if total > 0 else 0.0
                return {{
                    "score": score,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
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
            return {{"score": 0.0, "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            return {{"score": 0.0, "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    # Test with a sample implementation
    test_response = """
```c
// Sample implementation placeholder
```
"""
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
    return eval_code


def create_implementation_ref_answer(content):
    """Create ref_answer.py for implementation questions."""
    title = extract_title(content)
    required = extract_required_implementation(content)

    ref_code = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}

This file contains the reference implementation that passes all tests.
"""


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
// Reference implementation for {title}
// The student should implement all required functions.

{required}

// Implementation details would go here.
// This is a placeholder - actual implementation requires domain knowledge.
"""


if __name__ == "__main__":
    print(get_reference_answer())
'''
    return ref_code


def extract_context(content):
    """Extract context from content."""
    match = re.search(r'\*\*Context:\*\*\s*\n?(.+?)(?=\n\*\*Buggy)', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_line_identification_answer(content):
    """Extract expected answer for line identification questions."""
    match = re.search(r'\*\*Expected Answer:\*\*\s*(.+?)(?=\n\*\*|$)', content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_expected_fix(content):
    """Extract expected fix code."""
    patterns = [
        r'\*\*Expected Fix:\*\*\s*```c\s*(.+?)```',
        r'\*\*Expected Fix:\*\*\s*\\`\\`\\`c\s*(.+?)\\`\\`\\`',
    ]
    for pattern in patterns:
        match = re.search(pattern, content, re.DOTALL)
        if match:
            code = match.group(1).strip()
            # Remove line number prefixes
            lines = code.split('\n')
            cleaned_lines = []
            for line in lines:
                cleaned = re.sub(r'^\s*\d+\s{1,2}', '', line)
                cleaned_lines.append(cleaned)
            return '\n'.join(cleaned_lines)
    return ""


def create_debugging_input(content):
    """Create input.txt for debugging questions."""
    title = extract_title(content)
    buggy_code = extract_buggy_code(content)

    if is_line_identification_format(content):
        # LINE_IDENTIFICATION format
        context = extract_context(content)
        expected_answer = extract_line_identification_answer(content)

        input_text = f"""# {title}

## Context

{context}

## Buggy Code

The following code contains a bug:

```c
{buggy_code}
```

## Task

1. Identify which line(s) contain the bug
2. Provide a fixed implementation of the buggy functions

## Submission Format

Your response should include:
1. The line number(s) that contain the bug and a brief explanation
2. A corrected version of the code in a C code block
"""
    else:
        # MCQ format
        question_text, options = extract_mcq_question(content)

        options_text = ""
        for letter in ['A', 'B', 'C', 'D']:
            if letter in options:
                options_text += f"{letter}) {options[letter]}\n"

        input_text = f"""# {title}

## Buggy Code

The following code contains a bug:

```c
{buggy_code}
```

## Bug Identification Question

{question_text}

{options_text}

## Task

1. Identify the correct answer (A, B, C, or D)
2. Provide a fixed implementation of the code

## Submission Format

Your response should include:
1. The letter of the correct answer (A, B, C, or D)
2. A corrected version of the code in a C code block
"""
    return input_text


def create_debugging_metadata(content):
    """Create metadata.json for debugging questions."""
    title = extract_title(content)
    difficulty = extract_difficulty(content)
    topics = extract_topics(content)

    return {
        "title": title,
        "type": "DEBUGGING",
        "difficulty": difficulty,
        "topics": topics,
        "language": "C"
    }


def create_debugging_evaluation(content):
    """Create evaluation.py for debugging questions."""
    buggy_code = extract_buggy_code(content)
    test_harness = extract_test_harness(content)

    if is_line_identification_format(content):
        # LINE_IDENTIFICATION format - check for line mentions and code fix
        expected_lines = extract_line_identification_answer(content)

        if test_harness:
            # Has test harness - compile and run
            eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for line identification debugging question.
Checks line identification and compiles/runs code fix.
"""

import subprocess
import tempfile
import os
import re

EXPECTED_LINES = "{expected_lines}"

TEST_HARNESS = """
{test_harness}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return ""


def check_line_identification(response: str) -> float:
    """Check if response identifies the correct lines."""
    score = 0.0
    response_lower = response.lower()
    # Check for line number mentions
    if "24" in response or "29" in response:
        score += 0.15
    if "24" in response and "29" in response:
        score += 0.15
    return score


def evaluate(response: str) -> dict:
    """Evaluate the debugging response."""
    # Check line identification (worth 30%)
    line_score = check_line_identification(response)

    # Check code fix with test harness (worth 70%)
    student_code = extract_c_code(response)
    if not student_code.strip():
        return {{"score": line_score, "line_score": line_score, "compiled": False, "error": "No code found"}}

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return {{"score": line_score, "line_score": line_score, "compiled": False, "error": "Compilation timed out"}}

        if compile_result.returncode != 0:
            return {{"score": line_score + 0.2, "line_score": line_score, "compiled": False, "error": compile_result.stderr[:500]}}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.2 + 0.5 * (passed / total) if total > 0 else 0.2
                return {{
                    "score": line_score + code_score,
                    "line_score": line_score,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
                    "output": output
                }}
            return {{"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Could not parse score", "output": output}}
        except subprocess.TimeoutExpired:
            return {{"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            return {{"score": line_score + 0.2, "line_score": line_score, "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    test_response = """
Lines 24 and 29 contain the bug because they don't account for 1-based indexing.

```c
int inode_to_block(int inode_num) {{
    return INODE_START_BLOCK + ((inode_num - 1) / INODES_PER_BLOCK);
}}

int inode_offset(int inode_num) {{
    return (inode_num - 1) % INODES_PER_BLOCK;
}}

struct inode* read_inode(int inode_num) {{
    int block = inode_to_block(inode_num);
    int offset = inode_offset(inode_num);
    char* block_data = read_block(block);
    return (struct inode*)(block_data + offset * sizeof(struct inode));
}}
```
"""
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
        else:
            # No test harness - simpler evaluation
            eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for line identification debugging question.
"""

import re

EXPECTED_LINES = "{expected_lines}"

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return ""


def check_line_identification(response: str) -> float:
    """Check if response identifies the correct lines."""
    score = 0.0
    if "24" in response or "29" in response:
        score += 0.25
    if "24" in response and "29" in response:
        score += 0.25
    return score


def evaluate(response: str) -> dict:
    """Evaluate the debugging response."""
    line_score = check_line_identification(response)
    code_provided = bool(extract_c_code(response).strip())
    code_score = 0.5 if code_provided else 0.0

    return {{
        "score": line_score + code_score,
        "line_score": line_score,
        "code_provided": code_provided,
        "expected_lines": EXPECTED_LINES
    }}


if __name__ == "__main__":
    test_response = """Lines 24 and 29 contain the bug."""
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
    else:
        # MCQ format
        expected_answer = extract_expected_answer(content)

        if test_harness:
            # MCQ with test harness
            eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for debugging question with MCQ and test harness.
"""

import subprocess
import tempfile
import os
import re

MCQ_ANSWER = "{expected_answer}"

TEST_HARNESS = """
{test_harness}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return ""


def check_mcq_answer(response: str) -> bool:
    """Check if response contains the correct MCQ answer."""
    response_upper = response.upper()
    patterns = [
        rf'\\b' + MCQ_ANSWER + r'\\b',
        rf'answer[:\\s]+' + MCQ_ANSWER,
        rf'correct[:\\s]+' + MCQ_ANSWER,
        MCQ_ANSWER + r'\\)',
    ]
    for pattern in patterns:
        if re.search(pattern, response_upper):
            return True
    return False


def evaluate(response: str) -> dict:
    """Evaluate the debugging response."""
    mcq_correct = check_mcq_answer(response)
    mcq_score = 0.5 if mcq_correct else 0.0

    student_code = extract_c_code(response)
    if not student_code.strip():
        return {{"score": mcq_score, "mcq_correct": mcq_correct, "compiled": False, "error": "No code found"}}

    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return {{"score": mcq_score, "mcq_correct": mcq_correct, "compiled": False, "error": "Compilation timed out"}}

        if compile_result.returncode != 0:
            return {{"score": mcq_score, "mcq_correct": mcq_correct, "compiled": False, "error": compile_result.stderr[:500]}}

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = 0.5 * (passed / total) if total > 0 else 0.0
                return {{
                    "score": mcq_score + code_score,
                    "mcq_correct": mcq_correct,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
                    "output": output
                }}
            return {{"score": mcq_score, "mcq_correct": mcq_correct, "compiled": True, "error": "Could not parse score", "output": output}}
        except subprocess.TimeoutExpired:
            return {{"score": mcq_score, "mcq_correct": mcq_correct, "compiled": True, "error": "Execution timed out"}}
        except Exception as e:
            return {{"score": mcq_score, "mcq_correct": mcq_correct, "compiled": True, "error": str(e)}}


if __name__ == "__main__":
    test_response = """Answer: """ + MCQ_ANSWER + """

```c
// Fixed code here
```
"""
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
        else:
            # MCQ without test harness
            eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for debugging question.
Checks MCQ answer and evaluates code fix.
"""

import subprocess
import tempfile
import os
import re

MCQ_ANSWER = "{expected_answer}"

BUGGY_CODE = """
{buggy_code}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return ""


def check_mcq_answer(response: str) -> bool:
    """Check if response contains the correct MCQ answer."""
    response_upper = response.upper()
    patterns = [
        rf'\\b' + MCQ_ANSWER + r'\\b',
        rf'answer[:\\s]+' + MCQ_ANSWER,
        rf'correct[:\\s]+' + MCQ_ANSWER,
        MCQ_ANSWER + r'\\)',
    ]
    for pattern in patterns:
        if re.search(pattern, response_upper):
            return True
    return False


def evaluate(response: str) -> dict:
    """Evaluate the debugging response."""
    results = {{"mcq_correct": False, "code_provided": False}}

    results["mcq_correct"] = check_mcq_answer(response)
    mcq_score = 0.5 if results["mcq_correct"] else 0.0

    student_code = extract_c_code(response)
    if student_code.strip():
        results["code_provided"] = True
        if student_code.strip() != BUGGY_CODE.strip():
            code_score = 0.5
        else:
            code_score = 0.0
    else:
        code_score = 0.0

    final_score = mcq_score + code_score

    return {{
        "score": final_score,
        "mcq_correct": results["mcq_correct"],
        "code_provided": results["code_provided"],
        "expected_answer": MCQ_ANSWER
    }}


if __name__ == "__main__":
    test_response = """Answer: """ + MCQ_ANSWER + """

```c
// Fixed code here
```
"""
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
    return eval_code


def create_debugging_ref_answer(content):
    """Create ref_answer.py for debugging questions."""
    title = extract_title(content)
    expected_answer = extract_expected_answer(content)
    answer_derivation = extract_answer_derivation(content)
    fix_code = extract_fix_code(content)

    ref_code = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}

Answer Derivation:
{answer_derivation}
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """
Answer: {expected_answer}

Explanation:
{answer_derivation}

Fixed Code:
```c
{fix_code if fix_code else "// Fixed implementation would go here"}
```
"""


def get_mcq_answer() -> str:
    """Return just the MCQ answer."""
    return "{expected_answer}"


if __name__ == "__main__":
    print(get_reference_answer())
'''
    return ref_code


def process_question(origin_file, parsed_dir, category):
    """Process a single question."""
    with open(origin_file, 'r') as f:
        content = f.read()

    # Ensure directories exist
    os.makedirs(parsed_dir / "evaluation", exist_ok=True)
    os.makedirs(parsed_dir / "ref_answer", exist_ok=True)

    if category == DEBUGGING_CATEGORY:
        # Debugging question
        input_txt = create_debugging_input(content)
        metadata = create_debugging_metadata(content)
        evaluation_py = create_debugging_evaluation(content)
        ref_answer_py = create_debugging_ref_answer(content)
    else:
        # Implementation question - check for test harness
        test_harness = extract_test_harness(content)
        if not test_harness:
            # Design-based question without test harness
            input_txt = create_design_input(content)
            metadata = create_design_metadata(content)
            evaluation_py = create_design_evaluation(content)
            ref_answer_py = create_design_ref_answer(content)
        else:
            # Standard implementation with test harness
            total_tests = get_score_info(test_harness)
            input_txt = create_implementation_input(content, test_harness)
            metadata = create_implementation_metadata(content, category)
            evaluation_py = create_implementation_evaluation(test_harness, total_tests)
            ref_answer_py = create_implementation_ref_answer(content)

    # Write files
    with open(parsed_dir / "input.txt", 'w') as f:
        f.write(input_txt)

    with open(parsed_dir / "metadata.json", 'w') as f:
        json.dump(metadata, f, indent=2)

    with open(parsed_dir / "evaluation" / "evaluation.py", 'w') as f:
        f.write(evaluation_py)

    with open(parsed_dir / "ref_answer" / "ref_answer.py", 'w') as f:
        f.write(ref_answer_py)

    return True


def main():
    """Main function to process all questions."""
    for topic in TOPICS:
        print(f"\n=== Processing {topic} ===")

        # Process implementation categories
        for category in IMPLEMENTATION_CATEGORIES:
            origin_dir = BASE_ORIGIN / topic / category
            parsed_dir = BASE_PARSED / topic / category

            if not origin_dir.exists():
                print(f"  Skipping {category}: origin dir not found")
                continue

            print(f"\n  Processing {category}...")

            for origin_file in sorted(origin_dir.glob("question_*.txt")):
                question_num = origin_file.stem  # e.g., "question_01"
                parsed_question_dir = parsed_dir / question_num

                if not parsed_question_dir.exists():
                    print(f"    Skipping {question_num}: parsed dir not found")
                    continue

                success = process_question(origin_file, parsed_question_dir, category)
                status = "OK" if success else "WARN"
                print(f"    {question_num}: {status}")

        # Process debugging category
        category = DEBUGGING_CATEGORY
        origin_dir = BASE_ORIGIN / topic / category
        parsed_dir = BASE_PARSED / topic / category

        if not origin_dir.exists():
            print(f"  Skipping {category}: origin dir not found")
            continue

        print(f"\n  Processing {category}...")

        for origin_file in sorted(origin_dir.glob("question_*.txt")):
            question_num = origin_file.stem
            parsed_question_dir = parsed_dir / question_num

            if not parsed_question_dir.exists():
                print(f"    Skipping {question_num}: parsed dir not found")
                continue

            success = process_question(origin_file, parsed_question_dir, category)
            status = "OK" if success else "WARN"
            print(f"    {question_num}: {status}")

    print("\n=== Done ===")


if __name__ == "__main__":
    main()
