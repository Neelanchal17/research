#!/usr/bin/env python3
"""
Script to update new_feature_development questions with:
1. Evaluation criteria in input.txt
2. Performance metrics in evaluate.py (timing, efficiency)

This script modifies files in place. Run with --dry-run to preview changes.
"""

import os
import re
import sys
import argparse
from pathlib import Path
import shutil
from datetime import datetime

BASE_PATH = Path("/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed")
BACKUP_DIR = Path("/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/backups")

# Topic-specific evaluation criteria
EVALUATION_CRITERIA = {
    "hard_disk_drives": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, functions behave as specified
2. **Efficiency (30%)**: Execution time and algorithmic complexity
3. **Robustness (30%)**: Handles edge cases, no crashes or memory errors

Different algorithmic approaches may achieve different efficiency scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "flash_ssd": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, functions behave as specified
2. **Efficiency (30%)**: Write amplification, wear distribution
3. **Reliability (30%)**: Recovery works correctly, data consistency

Different FTL algorithms may achieve different efficiency scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "raid": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, data integrity maintained
2. **Efficiency (30%)**: Read/write performance, space utilization
3. **Reliability (30%)**: Fault tolerance, degraded mode operation

Different RAID implementations may achieve different efficiency scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "distributed_fs": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, consistency maintained
2. **Performance (30%)**: Latency, throughput
3. **Fault Tolerance (30%)**: Handles failures gracefully

Different distributed system approaches may achieve different performance scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "crash_consistency": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, crash recovery works
2. **Durability (30%)**: No data loss on crash
3. **Efficiency (30%)**: Write overhead, recovery time

Different journaling/logging approaches may achieve different efficiency scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "data_integrity": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, checksums computed correctly
2. **Detection (30%)**: Catches corruption accurately
3. **Efficiency (30%)**: Computation overhead, space usage

Different checksum/integrity algorithms may achieve different efficiency scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "file_system_api": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, API behaves as specified
2. **Performance (30%)**: Operation latency, throughput
3. **Scalability (30%)**: Handles large numbers of files/operations

Different implementation approaches may achieve different performance scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "file_system_implementation": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, file operations work correctly
2. **Space Efficiency (30%)**: Fragmentation, utilization
3. **Performance (30%)**: Read/write/seek times

Different allocation and indexing algorithms may achieve different efficiency scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "fast_file_system": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, layout is valid
2. **Locality (30%)**: Data grouping, cylinder utilization
3. **Performance (30%)**: Sequential and random access times

Different allocation strategies may achieve different locality scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "log_structured_fs": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, data integrity maintained
2. **Write Efficiency (30%)**: Write amplification, segment utilization
3. **GC Efficiency (30%)**: Cleaning overhead, live data copying

Different garbage collection algorithms may achieve different efficiency scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
""",

    "io_devices": """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass, device operations work
2. **Throughput (30%)**: Operations per second
3. **Latency (30%)**: Average and tail latency

Different I/O scheduling approaches may achieve different performance scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
"""
}

# Default criteria for topics not in the dict
DEFAULT_CRITERIA = """
## Evaluation Criteria

Your implementation will be evaluated on:

1. **Correctness (40%)**: All tests pass
2. **Efficiency (30%)**: Algorithmic complexity and execution time
3. **Robustness (30%)**: Handles edge cases correctly

Different algorithmic approaches may achieve different scores. You are free to choose any reasonable algorithm that meets the correctness requirements.
"""


def backup_file(file_path):
    """Create a backup of a file."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"{file_path.stem}_{timestamp}{file_path.suffix}"
    shutil.copy(file_path, backup_path)
    return backup_path


def update_input_txt(question_path, topic, dry_run=False):
    """Update input.txt to add evaluation criteria."""
    input_file = question_path / "input.txt"
    if not input_file.exists():
        print(f"  Warning: {input_file} does not exist")
        return False

    content = input_file.read_text()

    # Check if already has evaluation criteria
    if "## Evaluation Criteria" in content:
        print(f"  Skipping {input_file.name}: already has evaluation criteria")
        return False

    # Get criteria for this topic
    criteria = EVALUATION_CRITERIA.get(topic, DEFAULT_CRITERIA)

    # Find insertion point - before "## Important Implementation Guidelines" or at end
    insertion_point = content.find("## Important Implementation Guidelines")
    if insertion_point == -1:
        insertion_point = content.find("## Required API")
    if insertion_point == -1:
        insertion_point = len(content)

    # Insert evaluation criteria
    new_content = content[:insertion_point] + criteria + "\n" + content[insertion_point:]

    if dry_run:
        print(f"  Would update {input_file.name}")
        return True
    else:
        backup_file(input_file)
        input_file.write_text(new_content)
        print(f"  Updated {input_file.name}")
        return True


def update_evaluate_py(question_path, topic, dry_run=False):
    """Update evaluate.py to add timing metrics."""
    eval_file = question_path / "evaluate.py"
    if not eval_file.exists():
        print(f"  Warning: {eval_file} does not exist")
        return False

    content = eval_file.read_text()

    # Check if already has timing
    if "import time" in content and "execution_time" in content:
        print(f"  Skipping {eval_file.name}: already has timing metrics")
        return False

    # Add timing import if not present
    if "import time" not in content:
        content = content.replace(
            "import subprocess",
            "import subprocess\nimport time"
        )

    # Modify the run section to add timing
    # Look for the execution pattern
    if "run_result = subprocess.run" in content:
        # Add timing around execution
        old_pattern = '''            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )'''

        new_pattern = '''            start_time = time.time()
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            execution_time = time.time() - start_time'''

        content = content.replace(old_pattern, new_pattern)

        # Also add execution_time to result dict
        content = content.replace(
            '"compiled": True,',
            '"compiled": True,\n                    "execution_time": execution_time if "execution_time" in dir() else 0,'
        )

    if dry_run:
        print(f"  Would update {eval_file.name}")
        return True
    else:
        backup_file(eval_file)
        eval_file.write_text(content)
        print(f"  Updated {eval_file.name}")
        return True


def process_question(question_info, dry_run=False):
    """Process a single question."""
    topic = question_info["topic"]
    question = question_info["question"]
    path = question_info["path"]

    print(f"\nProcessing {topic}/{question}...")

    input_updated = update_input_txt(path, topic, dry_run)
    eval_updated = update_evaluate_py(path, topic, dry_run)

    return input_updated or eval_updated


def verify_ref_answer(question_path):
    """Run the ref_answer to verify it still works."""
    import subprocess

    eval_file = question_path / "evaluate.py"
    if not eval_file.exists():
        return None, "evaluate.py not found"

    try:
        result = subprocess.run(
            ["python3", str(eval_file)],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=question_path
        )
        return result.returncode == 0 or "PASS" in result.stdout or "passed" in result.stdout.lower(), result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return False, "Timeout"
    except Exception as e:
        return False, str(e)


def main():
    parser = argparse.ArgumentParser(description="Update new_feature_development questions")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files")
    parser.add_argument("--topic", type=str, help="Only process specific topic")
    parser.add_argument("--verify", action="store_true", help="Verify ref_answers after update")
    parser.add_argument("--question", type=str, help="Only process specific question (e.g., question_01)")
    args = parser.parse_args()

    # Get all questions
    questions = []
    for topic_dir in sorted(BASE_PATH.iterdir()):
        if not topic_dir.is_dir():
            continue
        if args.topic and topic_dir.name != args.topic:
            continue

        new_feat_dir = topic_dir / "new_feature_development"
        if new_feat_dir.exists():
            for q_dir in sorted(new_feat_dir.iterdir()):
                if q_dir.is_dir() and q_dir.name.startswith("question_"):
                    if args.question and q_dir.name != args.question:
                        continue
                    questions.append({
                        "topic": topic_dir.name,
                        "question": q_dir.name,
                        "path": q_dir
                    })

    print(f"Found {len(questions)} questions to process")
    if args.dry_run:
        print("DRY RUN - no files will be modified\n")

    updated_count = 0
    for q in questions:
        if process_question(q, args.dry_run):
            updated_count += 1

    print(f"\n{'Would update' if args.dry_run else 'Updated'} {updated_count} questions")

    if args.verify and not args.dry_run:
        print("\nVerifying ref_answers...")
        passed = 0
        failed = 0
        for q in questions:
            success, output = verify_ref_answer(q["path"])
            if success:
                print(f"  {q['topic']}/{q['question']}: PASS")
                passed += 1
            else:
                print(f"  {q['topic']}/{q['question']}: FAIL")
                print(f"    {output[:200]}...")
                failed += 1
        print(f"\nVerification: {passed} passed, {failed} failed")


if __name__ == "__main__":
    main()
