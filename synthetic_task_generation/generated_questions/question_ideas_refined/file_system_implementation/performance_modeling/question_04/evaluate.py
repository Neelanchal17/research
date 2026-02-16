#!/usr/bin/env python3
#!/usr/bin/env python3
"""Evaluation for metadata overhead modeling."""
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

print("Test 1: Small file uses direct pointers (no overhead)... ", end="")
try:
    overhead = indirect_overhead(40960)  # 10 blocks, all direct
    if overhead == 0:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {overhead})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 2: File needing indirect has overhead... ", end="")
try:
    overhead = indirect_overhead(100 * 4096)  # 100 blocks, needs indirect
    if overhead > 0:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {overhead})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 3: Extent overhead is 12 bytes per extent... ", end="")
try:
    overhead = extent_overhead(1000000, num_extents=5)
    if overhead == 60:  # 5 * 12
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {overhead})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 4: Extents win for large contiguous files... ", end="")
try:
    result = compare_schemes(100 * 1024 * 1024, num_extents=1)  # 100MB contiguous
    if result['winner'] == 'extent':
        print("PASS"); passed += 1
    else:
        print(f"FAIL (winner={result['winner']})")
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