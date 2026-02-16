#!/usr/bin/env python3
"""Evaluation for checksum performance modeling."""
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

print("Test 1: CRC32C with HW accel is fast... ", end="")
try:
    tp = calculate_throughput(3.0, 'crc32c', hw_accel=True)
    if tp > 10.0:  # Should be >10 GB/s with HW
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {tp} GB/s)")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 2: xxHash faster than SHA-256... ", end="")
try:
    xxhash_tp = calculate_throughput(3.0, 'xxhash')
    sha_tp = calculate_throughput(3.0, 'sha256', hw_accel=False)
    if xxhash_tp > sha_tp:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (xxhash={xxhash_tp}, sha256={sha_tp})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 3: Detects CPU bottleneck with slow checksum... ", end="")
try:
    result = find_bottleneck(3.0, 'sha256', io_bandwidth_gbps=10.0)
    if result['bottleneck'] == 'cpu':
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {result['bottleneck']})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 4: Detects I/O bottleneck with fast checksum... ", end="")
try:
    result = find_bottleneck(3.0, 'crc32c', io_bandwidth_gbps=0.5)
    if result['bottleneck'] == 'io':
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {result['bottleneck']})")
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