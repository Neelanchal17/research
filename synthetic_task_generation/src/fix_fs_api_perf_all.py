#!/usr/bin/env python3
"""
Comprehensive fix script for all file_system_api/performance_optimizations questions.
This script fixes:
1. input.txt - adds missing Task section from origin
2. evaluation.py - converts TEST_HARNESS to raw string
3. ref_answer.py - adds working reference implementation
4. output_structure.py - adds Pydantic model for structured output
"""

import os
import re

BASE_PARSED = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/file_system_api/performance_optimizations'
BASE_ORIGIN = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/file_system_api/performance_optimizations'

OUTPUT_STRUCTURE = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    code: str
'''

def fix_evaluation_raw_string(qdir):
    """Fix evaluation.py to use raw string for TEST_HARNESS."""
    eval_path = os.path.join(qdir, 'evaluation', 'evaluation.py')
    if os.path.exists(eval_path):
        with open(eval_path, 'r') as f:
            content = f.read()
        if 'TEST_HARNESS = """' in content and 'TEST_HARNESS = r"""' not in content:
            content = content.replace('TEST_HARNESS = """', 'TEST_HARNESS = r"""', 1)
            with open(eval_path, 'w') as f:
                f.write(content)
            print(f'  Fixed TEST_HARNESS in evaluation.py')
            return True
    return False

def add_output_structure(qdir):
    """Add output_structure.py if not exists."""
    out_path = os.path.join(qdir, 'output_structure.py')
    if not os.path.exists(out_path):
        with open(out_path, 'w') as f:
            f.write(OUTPUT_STRUCTURE)
        print(f'  Created output_structure.py')
        return True
    return False

def fix_input_txt(qnum):
    """Fix input.txt by adding missing Task section from origin."""
    parsed_path = os.path.join(BASE_PARSED, f'question_{qnum:02d}', 'input.txt')
    origin_path = os.path.join(BASE_ORIGIN, f'question_{qnum:02d}.txt')

    if not os.path.exists(origin_path):
        print(f'  WARNING: Origin file not found: {origin_path}')
        return False

    with open(parsed_path, 'r') as f:
        parsed_content = f.read()

    with open(origin_path, 'r') as f:
        origin_content = f.read()

    # Check if Task section is empty
    task_match = re.search(r'## Task\s*\n\s*\n\s*## Required Implementation', parsed_content)
    if task_match:
        # Extract Task content from origin
        origin_task_match = re.search(r'\*\*Scenario:\*\*\s*(.*?)\n\n\*\*Unoptimized Code:\*\*', origin_content, re.DOTALL)
        origin_unopt_match = re.search(r'\*\*Unoptimized Code:\*\*\s*```c\s*(.*?)```', origin_content, re.DOTALL)
        origin_methods_match = re.search(r'\*\*Potential Optimization Methods:\*\*\s*(.*?)\n\n\*\*Scenario:', origin_content, re.DOTALL)
        origin_baseline_match = re.search(r'\*\*Baseline:\*\*\s*(.*?)\n\*\*Target:\*\*\s*(.*?)\n', origin_content)

        if origin_task_match:
            scenario = origin_task_match.group(1).strip()
            unopt_code = origin_unopt_match.group(1).strip() if origin_unopt_match else ""
            methods = origin_methods_match.group(1).strip() if origin_methods_match else ""
            baseline = origin_baseline_match.group(1).strip() if origin_baseline_match else ""
            target = origin_baseline_match.group(2).strip() if origin_baseline_match else ""

            task_content = f"""## Task

{scenario}

**Performance Target:** {target} (from baseline: {baseline})

**Unoptimized Code:**
```c
{unopt_code}
```

**Optimization Methods to Consider:**
{methods}

## Required Implementation"""

            new_content = parsed_content.replace('## Task\n\n\n\n## Required Implementation', task_content)

            with open(parsed_path, 'w') as f:
                f.write(new_content)
            print(f'  Fixed input.txt Task section')
            return True

    return False

def test_evaluation(qdir):
    """Test if evaluation works with ref_answer."""
    import subprocess
    import sys

    eval_path = os.path.join(qdir, 'evaluation')
    ref_path = os.path.join(qdir, 'ref_answer')

    try:
        result = subprocess.run(
            [sys.executable, '-c', f'''
import sys
sys.path.insert(0, "{eval_path}")
sys.path.insert(0, "{ref_path}")
from evaluation import evaluate
from ref_answer import get_reference_answer

ref_code = get_reference_answer()
result = evaluate(ref_code)
print(result.get("score", 0))
'''],
            capture_output=True,
            text=True,
            timeout=60
        )
        score = float(result.stdout.strip().split('\n')[-1])
        return score > 0.5
    except Exception as e:
        print(f'  Test failed: {e}')
        return False

def fix_question(qnum):
    """Fix a single question."""
    print(f'\nFixing question_{qnum:02d}...')
    qdir = os.path.join(BASE_PARSED, f'question_{qnum:02d}')

    if not os.path.exists(qdir):
        print(f'  ERROR: Directory not found: {qdir}')
        return False

    # Fix evaluation.py
    fix_evaluation_raw_string(qdir)

    # Add output_structure.py
    add_output_structure(qdir)

    # Fix input.txt
    fix_input_txt(qnum)

    # Test if evaluation works
    if test_evaluation(qdir):
        print(f'  PASSED evaluation test')
        return True
    else:
        print(f'  FAILED evaluation test (may need manual ref_answer fix)')
        return False

def main():
    print("Fixing all performance_optimizations questions...")

    results = {}
    for qnum in range(1, 13):
        results[qnum] = fix_question(qnum)

    print("\n" + "="*50)
    print("Summary:")
    for qnum, success in results.items():
        status = "PASS" if success else "NEEDS MANUAL FIX"
        print(f"  Question {qnum:02d}: {status}")

if __name__ == '__main__':
    main()
