#!/usr/bin/env python3
#!/usr/bin/env python3
"""Evaluation for I/O latency modeling."""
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

print("Test 1: Software overhead is 1000ns... ", end="")
try:
    result = calculate_latency(4096)
    if result['software_ns'] == 1000:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {result['software_ns']})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 2: Hardware latency includes device + transfer... ", end="")
try:
    result = calculate_latency(8 * 1024 * 1024, pcie_bandwidth_gbps=8.0)  # 8MB
    # Transfer time = 8MB / 8GB/s = 1ms = 1e6 ns
    if result['hardware_ns'] > 1000000:  # Should be > 1ms
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {result['hardware_ns']})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 3: Small I/O is software bottleneck... ", end="")
try:
    bottleneck = identify_bottleneck(512)  # 512 bytes
    if bottleneck == 'software':
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {bottleneck})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 4: Large I/O is hardware bottleneck... ", end="")
try:
    bottleneck = identify_bottleneck(1024 * 1024)  # 1MB
    if bottleneck == 'hardware':
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {bottleneck})")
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