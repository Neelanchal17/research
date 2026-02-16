#!/usr/bin/env python3
"""
Script to fix all RAID questions from the origin format to the parsed format.
"""

import os
import re
import json

BASE_ORIGIN = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/raid"
BASE_PARSED = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/raid"

def extract_code_blocks(content):
    """Extract all code blocks from markdown."""
    pattern = r'```(?:c|C|python)?\s*(.*?)```'
    matches = re.findall(pattern, content, re.DOTALL)
    # Strip leading/trailing whitespace from each match
    return [m.strip() for m in matches]

def fix_printf_newlines(code):
    """Fix printf statements with weird newlines."""
    # Fix printf statements where \n" appears on separate lines
    # Pattern: printf("...\n
    # ");
    code = re.sub(r'printf\("([^"]*?)\\n\s*"\)', r'printf("\1\\n")', code)
    code = re.sub(r'printf\("([^"]*?)\\n\s*",', r'printf("\1\\n",', code)

    # Join lines where printf spans multiple lines
    lines = code.split('\n')
    fixed_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        # Check if this line ends with incomplete printf (ending with \n without closing quote)
        if 'printf("' in line and (line.rstrip().endswith('\\n') or ('"' in line and '");' not in line and not line.rstrip().endswith('")') and not line.rstrip().endswith('",'))):
            # Look for continuation lines
            combined = line.rstrip()
            j = i + 1
            while j < len(lines):
                next_line = lines[j].strip()
                if '");' in next_line or '",' in next_line or next_line.startswith('"'):
                    combined += next_line
                    j += 1
                    if '");' in next_line or '",\n' in next_line:
                        break
                else:
                    break
            fixed_lines.append(combined)
            i = j
            continue

        fixed_lines.append(line)
        i += 1

    result = '\n'.join(fixed_lines)

    # Additional fix: printf("...\n without proper newline
    # Match printf with content ending in \n followed by newline and ");
    result = re.sub(r'printf\("([^"]*?)\\n\n"\)', r'printf("\1\\n")', result)
    result = re.sub(r'printf\("([^"]*?)\\n\n",', r'printf("\1\\n",', result)

    return result

def parse_origin_question(content, category):
    """Parse an origin question file and extract components."""
    result = {
        "title": "",
        "type": "",
        "difficulty": "",
        "topics": [],
        "problem_statement": "",
        "required_impl": "",
        "test_harness": "",
        "expected_solution": "",
        "buggy_code": "",
        "mcq_answer": "",
        "expected_answer": "",
        "system_code": "",
        "total_points": 0,
        "pass_threshold": 0,
        "question_text": "",
        "mcq_options": "",
        "answer_derivation": ""
    }

    # Extract title
    title_match = re.search(r'^#\s*(?:[^:]+:\s*)?(.+?)(?:\n|$)', content, re.MULTILINE)
    if title_match:
        result["title"] = title_match.group(1).strip()

    # Extract type
    type_match = re.search(r'\*\*Type:\*\*\s*(.+)', content)
    if type_match:
        result["type"] = type_match.group(1).strip()

    # Extract difficulty
    diff_match = re.search(r'\*\*Difficulty:\*\*\s*(.+)', content)
    if diff_match:
        result["difficulty"] = diff_match.group(1).strip()

    # Extract topics
    topics_match = re.search(r'\*\*Topics:\*\*\s*(.+)', content)
    if topics_match:
        topics_str = topics_match.group(1).strip()
        result["topics"] = [t.strip() for t in topics_str.split(',')]

    # Extract question text for MCQ
    question_match = re.search(r'\*\*Question:\*\*\s*\n?(.*?)(?=\n[A-D]\)|$)', content, re.DOTALL)
    if question_match:
        result["question_text"] = question_match.group(1).strip()

    # Extract MCQ options
    options_match = re.search(r'([A-D]\).*?)(?=\*\*Expected Answer|$)', content, re.DOTALL)
    if options_match:
        result["mcq_options"] = options_match.group(1).strip()

    # Extract expected answer (for MCQ/CALCULATION)
    exp_ans_match = re.search(r'\*\*Expected Answer:\*\*\s*(.+?)(?:\n|$)', content)
    if exp_ans_match:
        result["expected_answer"] = exp_ans_match.group(1).strip()

    # Extract answer derivation
    deriv_match = re.search(r'\*\*Answer Derivation:\*\*\s*\n?(.*?)(?=\*\*|$)', content, re.DOTALL)
    if deriv_match:
        result["answer_derivation"] = deriv_match.group(1).strip()

    # Extract system code for performance modeling
    sys_code_match = re.search(r'\*\*System Code:\*\*.*?```(?:c|C)?\s*\n(.*?)```', content, re.DOTALL)
    if sys_code_match:
        result["system_code"] = sys_code_match.group(1).strip()

    # Extract task for performance modeling
    task_match = re.search(r'\*\*Task:\*\*\s*\n?(.*?)(?=\*\*Expected Answer|$)', content, re.DOTALL)
    if task_match:
        result["problem_statement"] = task_match.group(1).strip()

    # Extract problem statement for other types
    ps_match = re.search(r'\*\*(?:Problem Statement|Context):\*\*\s*\n?(.*?)(?=\*\*Required Implementation|```|$)', content, re.DOTALL)
    if ps_match and not result["problem_statement"]:
        result["problem_statement"] = ps_match.group(1).strip()

    # Determine section markers
    if "**Buggy Code:**" in content:
        # Debugging question
        buggy_start = content.find("**Buggy Code:**")
        test_start = content.find("**Test Harness:**")
        fix_start = content.find("**Expected Fix:**")
        eval_start = content.find("**Evaluation Script:**")

        # Extract buggy code (between Buggy Code and the next section)
        if buggy_start != -1:
            # Find end of buggy section - next major section
            buggy_end = len(content)
            for marker in ["**Question 1:**", "**Expected Answer:**", "**Expected Fix:**"]:
                pos = content.find(marker, buggy_start + 20)
                if pos != -1 and pos < buggy_end:
                    buggy_end = pos
            buggy_section = content[buggy_start:buggy_end]
            buggy_blocks = extract_code_blocks(buggy_section)
            if buggy_blocks:
                result["buggy_code"] = buggy_blocks[0]

        # Extract test harness
        if test_start != -1:
            # Test harness ends at Evaluation Script or end of file
            test_end = eval_start if eval_start != -1 and eval_start > test_start else len(content)
            test_section = content[test_start:test_end]
            test_blocks = extract_code_blocks(test_section)
            if test_blocks:
                result["test_harness"] = fix_printf_newlines(test_blocks[0])

        # Extract expected fix/solution
        if fix_start != -1:
            # Expected fix ends at Test Harness or Evaluation Script
            fix_end = len(content)
            if test_start != -1 and test_start > fix_start:
                fix_end = test_start
            elif eval_start != -1 and eval_start > fix_start:
                fix_end = eval_start
            fix_section = content[fix_start:fix_end]
            fix_blocks = extract_code_blocks(fix_section)
            if fix_blocks:
                result["expected_solution"] = fix_blocks[0]

        # Extract line number for MCQ answer
        line_match = re.search(r'\*\*Expected Answer:\*\*\s*(?:Line\s+)?(\d+)', content)
        if line_match:
            result["mcq_answer"] = line_match.group(1)

    elif "**Required Implementation:**" in content or "**Test Harness:**" in content:
        # Implementation question
        req_start = content.find("**Required Implementation:**")
        test_start = content.find("**Test Harness:**")
        sol_start = content.find("**Expected Solution:**")

        if req_start != -1:
            if test_start != -1:
                req_section = content[req_start:test_start]
            else:
                req_section = content[req_start:]
            req_blocks = extract_code_blocks(req_section)
            if req_blocks:
                result["required_impl"] = req_blocks[0]

        if test_start != -1:
            if sol_start != -1:
                test_section = content[test_start:sol_start]
            else:
                test_section = content[test_start:]
            test_blocks = extract_code_blocks(test_section)
            if test_blocks:
                result["test_harness"] = fix_printf_newlines(test_blocks[0])

        if sol_start != -1:
            sol_section = content[sol_start:]
            sol_blocks = extract_code_blocks(sol_section)
            if sol_blocks:
                result["expected_solution"] = sol_blocks[0]

    # Try to extract total points from test harness
    if result.get("test_harness"):
        score_match = re.search(r'Score:\s*%d/(\d+)', result["test_harness"])
        if score_match:
            result["total_points"] = int(score_match.group(1))
        else:
            score_match = re.search(r'(\d+)/(\d+)', result["test_harness"])
            if score_match:
                result["total_points"] = int(score_match.group(2))

    # Fallback for total points
    if result["total_points"] == 0:
        points_match = re.search(r'(?:Total[:\s]*)?(\d+)\s*(?:points|tests?)', content, re.IGNORECASE)
        if points_match:
            result["total_points"] = int(points_match.group(1))

    # Default values
    if result["total_points"] == 0:
        if category in ["basic_understanding", "performance_modeling"]:
            result["total_points"] = 1
        else:
            result["total_points"] = 4

    # Calculate pass threshold
    if result["total_points"] > 0:
        result["pass_threshold"] = max(1, int(result["total_points"] * 0.8))

    return result

def create_input_txt(parsed, category):
    """Create the input.txt content."""

    if category == "basic_understanding":
        # MCQ format
        content = f"""# Task: {parsed['title']}

**Type:** MULTIPLE_CHOICE
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

## Question

{parsed['question_text']}

{parsed['mcq_options']}

## Scoring

Select the correct answer (A, B, C, or D).
"""
        return content

    elif category == "performance_modeling":
        # Calculation format
        content = f"""# Task: {parsed['title']}

**Type:** CALCULATION
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

## System Code

```c
{parsed['system_code']}
```

## Task

{parsed['problem_statement']}

## Scoring

Provide the numerical answer with appropriate units.
"""
        return content

    elif category == "debugging":
        # Debugging format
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

Identify the line number where the bug occurs and explain why.

{parsed.get('problem_statement', '')}

## Part 2 - FIX_IMPLEMENTATION

Provide the corrected implementation.

## Test Harness

```c
{parsed['test_harness']}
```

## Scoring

Total {parsed['total_points']} points, Pass threshold {parsed['pass_threshold']}/{parsed['total_points']} ({int(100*parsed['pass_threshold']/parsed['total_points']) if parsed['total_points'] > 0 else 80}%)
"""
        return content

    else:
        # Implementation format (basic_implementation, new_feature_development, performance_optimizations)
        content = f"""# Task: {parsed['title']}

**Language:** C
**Difficulty:** {parsed['difficulty']}
**Topics:** {', '.join(parsed['topics'])}

{parsed.get('problem_statement', '')}

## Provided Code Structure

```c
{parsed['required_impl']}
```

## Your Task

Implement the functions declared in the provided code structure.

## Test Harness

```c
{parsed['test_harness']}
```

## Scoring

Total {parsed['total_points']} points, Pass threshold {parsed['pass_threshold']}/{parsed['total_points']} ({int(100*parsed['pass_threshold']/parsed['total_points']) if parsed['total_points'] > 0 else 80}%)
"""
        return content

def create_metadata_json(parsed, category):
    """Create the metadata.json content."""

    if category == "basic_understanding":
        metadata = {
            "title": parsed['title'],
            "type": "MCQ",
            "language": "N/A",
            "difficulty": parsed['difficulty'],
            "topics": parsed['topics'],
            "total_points": 1,
            "pass_threshold": 1,
            "expected_answer": parsed['expected_answer']
        }
    elif category == "performance_modeling":
        metadata = {
            "title": parsed['title'],
            "type": "CALCULATION",
            "language": "C",
            "difficulty": parsed['difficulty'],
            "topics": parsed['topics'],
            "total_points": 1,
            "pass_threshold": 1,
            "expected_answer": parsed['expected_answer']
        }
    elif category == "debugging":
        metadata = {
            "title": parsed['title'],
            "type": "DEBUGGING",
            "language": "C",
            "difficulty": parsed['difficulty'],
            "topics": parsed['topics'],
            "total_points": parsed['total_points'],
            "pass_threshold": parsed['pass_threshold'],
            "mcq_answer": parsed.get('mcq_answer', '')
        }
    else:
        metadata = {
            "title": parsed['title'],
            "type": "IMPLEMENTATION",
            "language": "C",
            "difficulty": parsed['difficulty'],
            "topics": parsed['topics'],
            "total_points": parsed['total_points'],
            "pass_threshold": parsed['pass_threshold']
        }

    return json.dumps(metadata, indent=2)

def escape_for_python_string(code):
    """Escape code for embedding in Python triple-quoted string."""
    # Escape backslashes first, then handle triple quotes
    code = code.replace('\\', '\\\\')
    code = code.replace("'''", "\\'\\'\\'")
    return code

def create_evaluation_py(parsed, category):
    """Create the evaluation.py content."""

    if category == "basic_understanding":
        expected = parsed.get('expected_answer', 'B')
        return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
Multiple choice question evaluation.
"""

import re

EXPECTED_ANSWER = "{expected}"

def extract_letter(response: str) -> str:
    """Extract the answer letter from response."""
    # Look for explicit answer patterns
    patterns = [
        r'[Aa]nswer[:\\s]+([A-Da-d])',
        r'\\b([A-Da-d])\\b.*(?:is|correct|right)',
        r'(?:choose|select|pick).*\\b([A-Da-d])\\b',
        r'^\\s*([A-Da-d])\\s*$',
        r'\\b([A-Da-d])\\)',
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.MULTILINE | re.IGNORECASE)
        if match:
            return match.group(1).upper()

    # Fallback: look for standalone letter
    letters = re.findall(r'\\b([A-Da-d])\\b', response)
    if letters:
        return letters[0].upper()
    return ""

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    parsed_answer = extract_letter(response)
    correct = parsed_answer == EXPECTED_ANSWER
    return {{
        "score": 1.0 if correct else 0.0,
        "expected": EXPECTED_ANSWER,
        "parsed": parsed_answer,
        "correct": correct
    }}

if __name__ == "__main__":
    test_response = "The answer is {expected}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

    elif category == "performance_modeling":
        expected = parsed.get('expected_answer', '0')
        # Extract numeric value
        num_match = re.search(r'([\d.]+)', expected)
        expected_num = num_match.group(1) if num_match else "0"

        return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
Calculation/numerical answer evaluation.
"""

import re

EXPECTED_VALUE = {expected_num}
TOLERANCE = 0.05  # 5% tolerance

def extract_number(response: str) -> float:
    """Extract the numerical answer from response."""
    # Look for numbers, prefer the last one as it's usually the final answer
    numbers = re.findall(r'(\\d+(?:\\.\\d+)?)', response)
    if numbers:
        return float(numbers[-1])
    return None

def evaluate(response: str) -> dict:
    """Evaluate the student's numerical answer."""
    parsed_value = extract_number(response)

    if parsed_value is None:
        return {{
            "score": 0.0,
            "expected": EXPECTED_VALUE,
            "parsed": None,
            "error": "Could not extract numerical answer"
        }}

    # Check if within tolerance
    if EXPECTED_VALUE == 0:
        correct = abs(parsed_value) < 0.01
    else:
        correct = abs(parsed_value - EXPECTED_VALUE) / EXPECTED_VALUE <= TOLERANCE

    return {{
        "score": 1.0 if correct else 0.0,
        "expected": EXPECTED_VALUE,
        "parsed": parsed_value,
        "correct": correct
    }}

if __name__ == "__main__":
    test_response = "The answer is {expected_num}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

    elif category == "debugging":
        mcq_answer = parsed.get('mcq_answer', '30')
        buggy_code = escape_for_python_string(parsed.get('buggy_code', ''))
        test_harness = escape_for_python_string(parsed.get('test_harness', ''))
        expected_solution = escape_for_python_string(parsed.get('expected_solution', ''))

        return f'''#!/usr/bin/env python3
"""
Evaluation script for: {parsed['title']}
Debugging question with line identification and code fix.
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = \'\'\'
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
\'\'\'

BUGGY_CODE = \'\'\'
{buggy_code}
\'\'\'

TEST_HARNESS = \'\'\'
{test_harness}
\'\'\'

MCQ_ANSWER = "{mcq_answer}"

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks."""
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
    # Look for line number mentions
    if re.search(r'line\\s*' + MCQ_ANSWER, response.lower()):
        return True
    if re.search(r'\\b' + MCQ_ANSWER + r'\\b', response):
        return True
    return False

def evaluate(response: str) -> dict:
    results = {{"line_correct": False, "code_score": 0.0}}

    # Check line identification (50% weight)
    results["line_correct"] = check_line_answer(response)

    # Check code implementation (50% weight)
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

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            line_score = 0.5 if results["line_correct"] else 0.0
            return {{"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": "Compilation timed out"}}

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
                # Combined: line worth 0.5, code worth 0.5
                final_score = (0.5 if results["line_correct"] else 0.0) + (0.5 * code_score)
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
    test_code = \'\'\'
Line {mcq_answer} contains the bug.

```c
{expected_solution}
```
\'\'\'
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

    else:
        # Implementation questions
        required_impl = escape_for_python_string(parsed.get('required_impl', ''))
        test_harness = escape_for_python_string(parsed.get('test_harness', ''))
        expected_solution = escape_for_python_string(parsed.get('expected_solution', ''))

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
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

{required_impl}
\'\'\'

TEST_HARNESS = \'\'\'
{test_harness}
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

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm'],
                capture_output=True,
                text=True,
                timeout=30
            )
        except subprocess.TimeoutExpired:
            return {{
                "score": 0.0,
                "compiled": False,
                "error": "Compilation timed out"
            }}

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
    test_code = \'\'\'
{expected_solution}
\'\'\'
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

def create_ref_answer_py(parsed, category):
    """Create the ref_answer.py content."""

    if category == "basic_understanding":
        expected = parsed.get('expected_answer', 'B')
        derivation = parsed.get('answer_derivation', '')

        return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}

Answer Derivation:
{derivation}
"""

EXPECTED_ANSWER = "{expected}"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

if __name__ == "__main__":
    print(f"Answer: {{get_reference_answer()}}")
'''

    elif category == "performance_modeling":
        expected = parsed.get('expected_answer', '0')
        derivation = parsed.get('answer_derivation', '')

        return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}

Answer Derivation:
{derivation}
"""

EXPECTED_ANSWER = "{expected}"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

if __name__ == "__main__":
    print(f"Answer: {{get_reference_answer()}}")
'''

    elif category == "debugging":
        mcq_answer = parsed.get('mcq_answer', '30')
        expected_solution = escape_for_python_string(parsed.get('expected_solution', ''))

        return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

MCQ_ANSWER = "{mcq_answer}"

REFERENCE_IMPLEMENTATION = \'\'\'
{expected_solution}
\'\'\'

def get_reference_answer() -> str:
    return f"Bug is at line {{MCQ_ANSWER}}\\n\\n{{REFERENCE_IMPLEMENTATION}}"

if __name__ == "__main__":
    print(get_reference_answer())
'''

    else:
        expected_solution = escape_for_python_string(parsed.get('expected_solution', ''))

        return f'''#!/usr/bin/env python3
"""
Reference answer for: {parsed['title']}
"""

REFERENCE_IMPLEMENTATION = \'\'\'
{expected_solution}
\'\'\'

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


if __name__ == "__main__":
    print(get_reference_answer())
'''

def process_question(category, question_num):
    """Process a single question."""
    origin_path = os.path.join(BASE_ORIGIN, category, f"question_{question_num:02d}.txt")
    parsed_dir = os.path.join(BASE_PARSED, category, f"question_{question_num:02d}")

    if not os.path.exists(origin_path):
        print(f"  Origin file not found: {origin_path}")
        return False

    # Read origin file
    with open(origin_path, 'r') as f:
        content = f.read()

    # Parse content
    parsed = parse_origin_question(content, category)

    # For non-MCQ/calculation types, require test harness
    if category not in ["basic_understanding", "performance_modeling"]:
        if not parsed['test_harness']:
            print(f"  Warning: No test harness found in {origin_path}")
            return False

    # Ensure directories exist
    os.makedirs(os.path.join(parsed_dir, "evaluation"), exist_ok=True)
    os.makedirs(os.path.join(parsed_dir, "ref_answer"), exist_ok=True)

    # Write files
    try:
        with open(os.path.join(parsed_dir, "input.txt"), 'w') as f:
            f.write(create_input_txt(parsed, category))

        with open(os.path.join(parsed_dir, "metadata.json"), 'w') as f:
            f.write(create_metadata_json(parsed, category))

        with open(os.path.join(parsed_dir, "evaluation", "evaluation.py"), 'w') as f:
            f.write(create_evaluation_py(parsed, category))

        with open(os.path.join(parsed_dir, "ref_answer", "ref_answer.py"), 'w') as f:
            f.write(create_ref_answer_py(parsed, category))

        print(f"  Processed question_{question_num:02d}")
        return True
    except Exception as e:
        print(f"  Error processing question_{question_num:02d}: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    categories = [
        "basic_implementation",
        "debugging",
        "new_feature_development",
        "performance_optimizations",
        "basic_understanding",
        "performance_modeling"
    ]

    for category in categories:
        print(f"\nProcessing {category}:")
        origin_dir = os.path.join(BASE_ORIGIN, category)

        if not os.path.exists(origin_dir):
            print(f"  Origin directory not found: {origin_dir}")
            continue

        # Find all question files
        files = sorted([f for f in os.listdir(origin_dir) if f.startswith("question_") and f.endswith(".txt")])

        for filename in files:
            num = int(filename.replace("question_", "").replace(".txt", ""))
            process_question(category, num)

if __name__ == "__main__":
    main()
