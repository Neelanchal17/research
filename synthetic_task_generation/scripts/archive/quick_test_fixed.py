#!/usr/bin/env python3
"""Quick test of key fixed questions."""

import subprocess
import sys
import re

QUESTIONS = [
    "raid/basic_implementation/question_01",
    "raid/basic_implementation/question_02",
    "raid/basic_implementation/question_03",
    "raid/basic_implementation/question_04",
    "hard_disk_drives/basic_implementation/question_01",
    "hard_disk_drives/basic_implementation/question_02",
    "hard_disk_drives/basic_implementation/question_03",
    "file_system_api/basic_implementation/question_01",
    "file_system_api/basic_implementation/question_02",
]

MODEL = "sglang-gpt-oss-120b"
TEST_SCRIPT = "/home/daixuan2/Storage-System-Design-Benchmark/test_eval_unified.py"

for q in QUESTIONS:
    task_path = f"generated_questions/claude-code-parsed/{q}"
    print(f"Testing {q}...", end=" ", flush=True)

    try:
        result = subprocess.run(
            [sys.executable, TEST_SCRIPT, '--model', MODEL, '--task_path', task_path],
            capture_output=True,
            text=True,
            timeout=120,
            cwd="/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation"
        )
        output = result.stdout + result.stderr

        score = 0.0
        if 'score=' in output:
            score_match = re.search(r'score=([0-9.]+)', output)
            if score_match:
                score = float(score_match.group(1))

        status = "PASS" if score >= 0.5 else "FAIL"
        print(f"{status} (score={score:.2f})")

    except subprocess.TimeoutExpired:
        print("TIMEOUT")
    except Exception as e:
        print(f"ERROR: {e}")
