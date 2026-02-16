#!/usr/bin/env python3
"""
Evaluation script for: The 'Matrix' Ticker Driver
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import os
import re


# Default headers that were previously in HEADER_CODE
STUDENT_HEADERS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    
    # If no code blocks, assume the whole response might be code if it looks like C
    if "#include" in response or "mt80_print_char" in response:
        return response
        
    return ""

def evaluate(response: str) -> dict:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response)
    if not student_code:
         return {
            "score": 0.0,
            "compiled": False,
            "error": "No C code found in response"
        }

    # Prepend headers to student code to match previous environment
    full_student_code = STUDENT_HEADERS + '\n' + student_code

    # Path to harness.c
    harness_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harness.c')
    
    if not os.path.exists(harness_path):
        return {
            "score": 0.0,
            "compiled": False,
            "error": f"Harness file not found at {harness_path}"
        }

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_student_code)

        # Compile linking against harness.c
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, harness_path],
            capture_output=True,
            text=True,
            timeout=10
        )

        if compile_result.returncode != 0:
            return {
                "score": 0.0,
                "compiled": False,
                "error": "Compilation Error:\n" + compile_result.stderr
            }

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=5
            )
            output = run_result.stdout
            
            # Parse score
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return {
                    "score": passed / total if total > 0 else 0,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
            else:
                return {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score output.",
                    "output": output
                }

        except subprocess.TimeoutExpired:
            return {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out (Infinite loop?)"
            }
        except Exception as e:
            return {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }

if __name__ == "__main__":
    # Self-test with reference answer if executed directly
    try:
        import sys
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from ref_answer.ref_answer import get_reference_answer
        
        print("Running self-test with reference answer...")
        result = evaluate(get_reference_answer())
        print(result)
    except ImportError:
        print("Could not import reference answer for self-test.")
