#!/usr/bin/env python3
import subprocess
import sys
import re

QUESTIONS = [
    "raid/basic_implementation/question_01",
    "raid/basic_implementation/question_02",
    "raid/basic_implementation/question_03",
    "raid/basic_implementation/question_04",
]

for q in QUESTIONS:
    print(f"Testing {q} (3 trials):")
    scores = []
    for trial in range(3):
        result = subprocess.run(
            [sys.executable, "/home/daixuan2/Storage-System-Design-Benchmark/test_eval_unified.py",
             "--model", "sglang-gpt-oss-120b",
             "--task_path", f"generated_questions/claude-code-parsed/{q}"],
            capture_output=True, text=True, timeout=120,
            cwd="/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation"
        )
        output = result.stdout + result.stderr
        match = re.search(r'score=([0-9.]+)', output)
        score = float(match.group(1)) if match else 0.0
        scores.append(score)
        print(f"  Trial {trial+1}: {score:.2f}")
    avg = sum(scores)/len(scores)
    max_s = max(scores)
    print(f"  AVG: {avg:.2f}, MAX: {max_s:.2f}, PASS: {max_s >= 0.5}")
    print()
