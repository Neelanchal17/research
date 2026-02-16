#!/usr/bin/env python3
"""Evaluation for DMA Transfer Time and PCIe Bandwidth Modeling"""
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
total = 5

''' + code + '''

print("Test 1: PCIe Gen3 x4 bandwidth is 4 GB/s... ", end="")
try:
    bw = pcie_bandwidth_gbps(gen=3, lanes=4)
    if abs(bw - 4.0) < 0.01:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {bw})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 2: PCIe Gen4 x16 bandwidth is 32 GB/s... ", end="")
try:
    bw = pcie_bandwidth_gbps(gen=4, lanes=16)
    if abs(bw - 32.0) < 0.01:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {bw})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 3: DMA transfer time accounts for overhead... ", end="")
try:
    # 1KB transfer on Gen4 x4 (8 GB/s raw)
    # With MPS=256, need 4 TLPs, each with 24 bytes overhead
    # Total: 1024 + 4*24 = 1120 bytes at 8 GB/s
    time_ns = dma_transfer_time_ns(1024, gen=4, lanes=4)
    # Expected: ~140ns (1120 bytes / 8 GB/s)
    if 100 < time_ns < 200:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {time_ns})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 4: Larger transfers have less relative overhead... ", end="")
try:
    small_time = dma_transfer_time_ns(256, gen=4, lanes=4)
    large_time = dma_transfer_time_ns(4096, gen=4, lanes=4)
    # Large transfer should have better efficiency
    small_rate = 256 / small_time  # bytes per ns
    large_rate = 4096 / large_time
    if large_rate > small_rate:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (small_rate={small_rate}, large_rate={large_rate})")
except Exception as e:
    print(f"FAIL ({e})")

print("Test 5: Optimal DMA size calculation... ", end="")
try:
    # With 10% overhead threshold
    opt_size = optimal_dma_size(gen=4, lanes=4, overhead_ratio=0.1)
    # Should be around 216 bytes (24 overhead / 0.1 = 240, round to MPS boundary)
    if 200 <= opt_size <= 300:
        print("PASS"); passed += 1
    else:
        print(f"FAIL (got {opt_size})")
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
