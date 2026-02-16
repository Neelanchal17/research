#!/usr/bin/env python3
"""Evaluation for syscall overhead modeling."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

def evaluate_llm_response(response: Response_structure):
    code = response.code
    if not code.strip():
        return (False, {"error": "No code found", "score": 0.0}, 0.0, None)

    test_code = '''
import sys
passed = 0
total = 4

''' + code + '''

print("Test 1: read_write needs one syscall per I/O... ", end="")
try:
    sc = calculate_syscalls(1000, 'read_write')
    if sc == 1000:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {sc})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 2: readv_writev batches up to 1024... ", end="")
try:
    sc = calculate_syscalls(2000, 'readv_writev')
    if sc == 2:  # ceil(2000/1024)
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {sc})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 3: io_uring uses queue_depth batching... ", end="")
try:
    sc = calculate_syscalls(1000, 'io_uring', queue_depth=64)
    if sc == 16:  # ceil(1000/64)
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {sc})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 4: io_uring has lowest overhead... ", end="")
try:
    result = compare_apis(10000, queue_depth=128)
    io_uring_overhead = result['io_uring']['overhead_ns']
    read_write_overhead = result['read_write']['overhead_ns']
    if io_uring_overhead < read_write_overhead:
        print("PASS"); passed += 1
    else:
        print(f"FAIL")
except Exception as e:
    print(f"FAIL ({e})")

print(f"\\nScore: {passed}/{total}")
'''

    import tempfile
    import subprocess

    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = os.path.join(tmpdir, 'test.py')
        with open(test_file, 'w') as f:
            f.write(test_code)

        try:
            result = subprocess.run(['python3', test_file],
                                   capture_output=True, text=True, timeout=30)
            output = result.stdout
            import re
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                p = int(score_match.group(1))
                t = int(score_match.group(2))
                score = p / t
                return (score >= 0.5, {"passed": p, "total": t, "output": output, "score": score}, score, None)
            return (False, {"error": "Could not parse score", "output": output, "score": 0.0}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"error": "Execution timed out", "score": 0.0}, 0.0, None)
        except Exception as e:
            return (False, {"error": str(e), "score": 0.0}, 0.0, None)
```
