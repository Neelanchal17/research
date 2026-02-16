#!/usr/bin/env python3
"""Evaluation for journal performance modeling."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

def evaluate_llm_response(response: Response_structure):
    code = response.code
    if not code.strip():
        return (False, {"error": "No code found", "score": 0.0}, 0.0, None)

    # Create test environment
    test_code = '''
import sys
passed = 0
total = 4

# Test student's implementation
''' + code + '''

print("Test 1: WRITEBACK has lowest latency... ", end="")
try:
    result = compare_modes(150, 200, 10, 100)
    if result['writeback'] < result['ordered'] < result['data']:
        print("PASS"); passed += 1
    else:
        print("FAIL")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 2: DATA includes data blocks in journal... ", end="")
try:
    lat_wb = calculate_commit_latency(150, 200, 10, 100, 'writeback')
    lat_data = calculate_commit_latency(150, 200, 10, 100, 'data')
    if lat_data > lat_wb * 2:  # DATA should be significantly higher
        print("PASS"); passed += 1
    else:
        print("FAIL")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 3: Higher bandwidth reduces latency... ", end="")
try:
    lat_slow = calculate_commit_latency(100, 200, 10, 100, 'ordered')
    lat_fast = calculate_commit_latency(200, 200, 10, 100, 'ordered')
    if lat_fast < lat_slow:
        print("PASS"); passed += 1
    else:
        print("FAIL")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 4: More blocks increases latency... ", end="")
try:
    lat_small = calculate_commit_latency(150, 200, 5, 50, 'data')
    lat_large = calculate_commit_latency(150, 200, 20, 200, 'data')
    if lat_large > lat_small:
        print("PASS"); passed += 1
    else:
        print("FAIL")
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