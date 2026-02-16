#!/usr/bin/env python3
"""
Conversion script to transform question_XX.txt files into the new folder structure.

Current format (question_XX.txt):
    # Title
    **Type:** ...
    **Difficulty:** ...
    **Topics:** ...
    **System Code:**
    ```c
    ...
    ```
    **Task:**
    ...
    **Expected Answer:** ...
    **Evaluation Script:**
    ```python
    ...
    ```
    **Answer Derivation:**
    ...

New structure (question_XX/):
    question_XX/
    ├── input.txt           # Question body (task + code + background)
    ├── metadata.json       # Type, Difficulty, Topics, Expected Answer
    ├── evaluation/
    │   └── evaluation.py   # evaluate(response: str) -> dict
    ├── ref_answer/
    │   └── ref_answer.py   # Reference answer script
    └── contributor.txt     # Contributors

Usage:
    python convert_questions.py --input_dir /path/to/topic/category
    python convert_questions.py --base_dir /path/to/claude-code-parsed  # Convert all
"""

import argparse
import os
import re
import json
import shutil
from pathlib import Path


def parse_question_file(file_path: str) -> dict:
    """Parse a question_XX.txt file and extract components."""
    with open(file_path, 'r') as f:
        content = f.read()

    result = {}

    # Extract title (first line starting with #)
    title_match = re.search(r'^#\s*(.+)$', content, re.MULTILINE)
    result['title'] = title_match.group(1).strip() if title_match else "Unknown"

    # Extract Type
    type_match = re.search(r'\*\*Type:\*\*\s*(.+?)(?:\n|$)', content)
    result['type'] = type_match.group(1).strip() if type_match else "CALCULATION"

    # Extract Difficulty
    diff_match = re.search(r'\*\*Difficulty:\*\*\s*(.+?)(?:\n|$)', content)
    result['difficulty'] = diff_match.group(1).strip() if diff_match else "Medium"

    # Extract Topics
    topics_match = re.search(r'\*\*Topics:\*\*\s*(.+?)(?:\n|$)', content)
    if topics_match:
        topics_str = topics_match.group(1).strip()
        result['topics'] = [t.strip() for t in topics_str.split(',')]
    else:
        result['topics'] = []

    # Extract System Code (C code block)
    code_match = re.search(r'\*\*System Code:\*\*\s*```c\s*(.*?)```', content, re.DOTALL)
    result['system_code'] = code_match.group(1).strip() if code_match else ""

    # Extract Task
    task_match = re.search(r'\*\*Task:\*\*\s*(.*?)(?=\*\*Expected Answer:|\*\*Evaluation Script:|$)', content, re.DOTALL)
    result['task'] = task_match.group(1).strip() if task_match else ""

    # Extract Expected Answer
    answer_match = re.search(r'\*\*Expected Answer:\*\*\s*(.+?)(?:\n\n|\*\*|$)', content)
    result['expected_answer'] = answer_match.group(1).strip() if answer_match else ""

    # Extract Evaluation Script (Python code block)
    eval_match = re.search(r'\*\*Evaluation Script:\*\*\s*```python\s*(.*?)```', content, re.DOTALL)
    result['evaluation_script'] = eval_match.group(1).strip() if eval_match else ""

    # Extract Answer Derivation
    deriv_match = re.search(r'\*\*Answer Derivation:\*\*\s*(.*?)(?=\n\n\n|$)', content, re.DOTALL)
    result['answer_derivation'] = deriv_match.group(1).strip() if deriv_match else ""

    return result


def create_input_txt(parsed: dict) -> str:
    """Create the input.txt content."""
    lines = []
    lines.append(f"# {parsed['title']}")
    lines.append("")
    lines.append("## System Code")
    lines.append("")
    lines.append("```c")
    lines.append(parsed['system_code'])
    lines.append("```")
    lines.append("")
    lines.append("## Task")
    lines.append("")
    lines.append(parsed['task'])

    return "\n".join(lines)


def create_metadata_json(parsed: dict) -> dict:
    """Create the metadata.json content."""
    return {
        "title": parsed['title'],
        "type": parsed['type'],
        "difficulty": parsed['difficulty'],
        "topics": parsed['topics'],
        "expected_answer": parsed['expected_answer']
    }


def create_evaluation_py(parsed: dict) -> str:
    """Create the evaluation.py content."""
    lines = []
    lines.append('#!/usr/bin/env python3')
    lines.append('"""')
    lines.append(f"Evaluation script for: {parsed['title']}")
    lines.append('"""')
    lines.append('')

    # Add the evaluation function
    if parsed['evaluation_script']:
        lines.append(parsed['evaluation_script'])
    else:
        # Default evaluation
        lines.append('def evaluate(response: str) -> dict:')
        lines.append('    """Evaluate the response."""')
        lines.append('    return {"score": 0.0, "error": "No evaluation script defined"}')

    lines.append('')
    lines.append('')
    lines.append('if __name__ == "__main__":')
    lines.append('    # Test with expected answer')
    lines.append(f'    test_response = "{parsed["expected_answer"]}"')
    lines.append('    result = evaluate(test_response)')
    lines.append('    print(f"Test result: {result}")')
    lines.append('')

    return "\n".join(lines)


def create_ref_answer_py(parsed: dict) -> str:
    """Create the ref_answer.py content."""
    lines = []
    lines.append('#!/usr/bin/env python3')
    lines.append('"""')
    lines.append(f"Reference answer for: {parsed['title']}")
    lines.append('')
    lines.append('Answer Derivation:')
    for line in parsed['answer_derivation'].split('\n'):
        lines.append(f"    {line}")
    lines.append('"""')
    lines.append('')
    lines.append('')
    lines.append('def get_reference_answer() -> str:')
    lines.append(f'    """Return the reference answer."""')
    lines.append(f'    return "{parsed["expected_answer"]}"')
    lines.append('')
    lines.append('')
    lines.append('if __name__ == "__main__":')
    lines.append('    print(get_reference_answer())')
    lines.append('')

    return "\n".join(lines)


def convert_question(question_file: str, remove_original: bool = True) -> bool:
    """Convert a single question_XX.txt file to the new folder structure."""
    file_path = Path(question_file)

    if not file_path.exists():
        print(f"  Error: File not found: {question_file}")
        return False

    if not file_path.name.startswith("question_") or not file_path.name.endswith(".txt"):
        print(f"  Skipping non-question file: {file_path.name}")
        return False

    # Parse the question
    try:
        parsed = parse_question_file(str(file_path))
    except Exception as e:
        print(f"  Error parsing {file_path.name}: {e}")
        return False

    # Create folder name (e.g., question_01 from question_01.txt)
    folder_name = file_path.stem  # question_01
    folder_path = file_path.parent / folder_name

    # Create directory structure
    try:
        folder_path.mkdir(exist_ok=True)
        (folder_path / "evaluation").mkdir(exist_ok=True)
        (folder_path / "ref_answer").mkdir(exist_ok=True)

        # Write input.txt
        with open(folder_path / "input.txt", 'w') as f:
            f.write(create_input_txt(parsed))

        # Write metadata.json
        with open(folder_path / "metadata.json", 'w') as f:
            json.dump(create_metadata_json(parsed), f, indent=2)

        # Write evaluation/evaluation.py
        with open(folder_path / "evaluation" / "evaluation.py", 'w') as f:
            f.write(create_evaluation_py(parsed))

        # Write ref_answer/ref_answer.py
        with open(folder_path / "ref_answer" / "ref_answer.py", 'w') as f:
            f.write(create_ref_answer_py(parsed))

        # Write contributor.txt
        with open(folder_path / "contributor.txt", 'w') as f:
            f.write("Daixuan Li, claude\n")

        # Remove original file if requested
        if remove_original:
            file_path.unlink()

        return True

    except Exception as e:
        print(f"  Error creating folder structure for {file_path.name}: {e}")
        # Clean up on failure
        if folder_path.exists():
            shutil.rmtree(folder_path)
        return False


def convert_directory(dir_path: str, remove_original: bool = True) -> tuple:
    """Convert all question_XX.txt files in a directory."""
    dir_path = Path(dir_path)

    if not dir_path.exists():
        print(f"Directory not found: {dir_path}")
        return 0, 0

    # Find all question_XX.txt files
    question_files = sorted(dir_path.glob("question_*.txt"))

    if not question_files:
        return 0, 0

    print(f"\nConverting {len(question_files)} questions in {dir_path}")

    success = 0
    failed = 0

    for qf in question_files:
        result = convert_question(str(qf), remove_original)
        if result:
            success += 1
            print(f"  Converted: {qf.name}")
        else:
            failed += 1

    return success, failed


def convert_all(base_dir: str, remove_original: bool = True) -> dict:
    """Convert all questions in the entire base directory structure."""
    base_path = Path(base_dir)

    if not base_path.exists():
        print(f"Base directory not found: {base_dir}")
        return {}

    results = {}
    total_success = 0
    total_failed = 0

    # Iterate through topic/category structure
    for topic_dir in sorted(base_path.iterdir()):
        if not topic_dir.is_dir():
            continue

        print(f"\n{'='*60}")
        print(f"Topic: {topic_dir.name}")
        print(f"{'='*60}")

        for category_dir in sorted(topic_dir.iterdir()):
            if not category_dir.is_dir():
                continue

            success, failed = convert_directory(str(category_dir), remove_original)

            key = f"{topic_dir.name}/{category_dir.name}"
            results[key] = {"success": success, "failed": failed}

            total_success += success
            total_failed += failed

    # Summary
    print(f"\n{'='*60}")
    print("CONVERSION SUMMARY")
    print(f"{'='*60}")
    print(f"Total converted: {total_success}")
    print(f"Total failed: {total_failed}")

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Convert question_XX.txt files to new folder structure"
    )
    parser.add_argument("--input_dir", type=str,
                       help="Path to a single category directory")
    parser.add_argument("--base_dir", type=str,
                       help="Path to base directory (converts all topics/categories)")
    parser.add_argument("--keep_original", action="store_true",
                       help="Keep original .txt files (default: remove them)")

    args = parser.parse_args()

    if not args.input_dir and not args.base_dir:
        parser.error("Must specify either --input_dir or --base_dir")

    if args.input_dir and args.base_dir:
        parser.error("Cannot specify both --input_dir and --base_dir")

    remove_original = not args.keep_original

    if args.input_dir:
        success, failed = convert_directory(args.input_dir, remove_original)
        print(f"\nConverted: {success}, Failed: {failed}")
    else:
        convert_all(args.base_dir, remove_original)


if __name__ == "__main__":
    main()
