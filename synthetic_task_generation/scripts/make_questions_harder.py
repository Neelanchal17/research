#!/usr/bin/env python3
"""
Script to make new_feature_development questions harder:
1. Increase pass threshold from 0.5 to 0.7
2. Add more test cases to code-based questions
3. Make design questions require higher coverage (0.8 instead of 0.5)
4. Add stricter performance requirements
"""

import os
import re
import sys
from pathlib import Path

BASE_PATH = Path("/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed")

def update_pass_threshold(content: str, old_threshold: float = 0.5, new_threshold: float = 0.7) -> str:
    """Update pass threshold in evaluate.py."""
    # Pattern for: passed = score >= 0.5
    patterns = [
        (r'_passed\s*=\s*_score\s*>=\s*0\.5', f'_passed = _score >= {new_threshold}'),
        (r'passed\s*=\s*score\s*>=\s*0\.5', f'passed = score >= {new_threshold}'),
        (r"'passed':\s*max\(scores\)\s*>=\s*0\.5", f"'passed': max(scores) >= {new_threshold}"),
    ]

    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)

    return content

def add_more_tests_to_harness(content: str) -> str:
    """Add additional test cases to TEST_HARNESS."""
    # This is complex and question-specific, so we'll do it selectively
    # For now, just return content unchanged
    return content

def make_design_questions_stricter(content: str) -> str:
    """Make design questions require higher concept coverage."""
    # Change threshold from 0.5 to 0.8 for design questions
    content = re.sub(
        r'passed\s*=\s*score\s*>=\s*0\.5',
        'passed = score >= 0.8',
        content
    )
    return content

def add_performance_penalty(content: str) -> str:
    """Add penalty for slow/inefficient solutions."""
    # Look for execution_time tracking and add penalty
    if 'execution_time' in content and 'total_score' not in content:
        # Add time penalty after score calculation
        penalty_code = '''
            # Time penalty for slow solutions
            if 'execution_time' in dir() and execution_time > 1.0:
                _score = _score * 0.8  # 20% penalty for slow solutions
'''
        # Try to insert before return statement
        content = re.sub(
            r'(\s+return\s+\(_passed,)',
            penalty_code + r'\1',
            content,
            count=1
        )
    return content

def process_evaluate_py(file_path: Path, is_design_based: bool) -> bool:
    """Process a single evaluate.py file."""
    try:
        content = file_path.read_text()
        original = content

        if is_design_based:
            content = make_design_questions_stricter(content)
        else:
            content = update_pass_threshold(content, 0.5, 0.7)
            content = add_performance_penalty(content)

        if content != original:
            file_path.write_text(content)
            return True
        return False
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False

def is_design_based_question(question_path: Path) -> bool:
    """Check if question is design-based by looking at output_structure.py."""
    output_struct = question_path / "output_structure.py"
    if output_struct.exists():
        content = output_struct.read_text()
        return "design:" in content
    return False

def main():
    questions_updated = 0

    for topic_dir in sorted(BASE_PATH.iterdir()):
        if not topic_dir.is_dir():
            continue

        new_feat_dir = topic_dir / "new_feature_development"
        if not new_feat_dir.exists():
            continue

        for q_dir in sorted(new_feat_dir.iterdir()):
            if not q_dir.is_dir() or not q_dir.name.startswith("question_"):
                continue

            eval_file = q_dir / "evaluate.py"
            if not eval_file.exists():
                continue

            is_design = is_design_based_question(q_dir)
            question_id = f"{topic_dir.name}/{q_dir.name}"

            if process_evaluate_py(eval_file, is_design):
                q_type = "design" if is_design else "code"
                print(f"Updated ({q_type}): {question_id}")
                questions_updated += 1

    print(f"\nTotal questions updated: {questions_updated}")

if __name__ == "__main__":
    main()
