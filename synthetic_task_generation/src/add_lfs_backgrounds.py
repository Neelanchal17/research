#!/usr/bin/env python3
"""
Script to add background descriptions to log_structured_fs questions
that are missing them.
"""

import os
import re

# Base directory for log_structured_fs questions
BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/log_structured_fs"

# Question types that need backgrounds added
QUESTION_TYPES = ["new_feature_development", "performance_modeling", "performance_optimizations"]

# Background descriptions for LFS - tailored to each question type
BACKGROUNDS = {
    "new_feature_development": """## Background
A Log-Structured File System (LFS) writes all data and metadata sequentially to a log, treating the disk as a circular buffer. This design enables high write throughput by converting random writes into sequential ones. Key LFS components include the inode map (imap) for tracking inode locations, segments that batch multiple writes together, and checkpoint regions that store consistent snapshots of the file system state. The garbage collection (or segment cleaning) process reclaims space by identifying segments with obsolete data, copying live blocks to new segments, and marking the original segments as free. LFS's append-only nature naturally supports features like snapshots and versioning since old data is preserved until segments are cleaned.

""",
    "performance_modeling": """## Background
A Log-Structured File System (LFS) achieves high write performance by buffering writes in memory and flushing them sequentially to disk as large segments. The key performance equation for LFS is write efficiency F = D / (D + R * T_pos), where D is the segment (buffer) size, R is the peak disk bandwidth, and T_pos is the positioning time (seek + rotational latency). Larger segments amortize the positioning overhead over more data, improving efficiency. Additionally, segment cleaning overhead depends on the utilization of segments being cleaned - if a segment has utilization u, cleaning requires reading the entire segment but only rewriting u fraction of live data, making the cleaning cost proportional to 1/(1-u).

""",
    "performance_optimizations": """## Background
A Log-Structured File System (LFS) maximizes write performance by buffering small writes into large segments before flushing them sequentially to disk. Key optimization opportunities include: segment sizing to balance memory usage against write efficiency, write buffering strategies to minimize the number of disk operations, segment cleaning policies (like cost-benefit or greedy selection) to reduce garbage collection overhead, and inode map caching to speed up lookups. The fundamental trade-off in LFS is between write performance and cleaning cost - higher disk utilization means more cleaning work is needed, while lower utilization wastes disk space.

"""
}


def add_background_to_file(filepath: str, question_type: str) -> bool:
    """
    Add a background section to the input.txt file if it doesn't already have one.

    Returns True if the file was modified, False otherwise.
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
        return False

    # Check if background section already exists
    if "## Background" in content:
        print(f"  Skipping (already has background): {filepath}")
        return False

    # Find the position after the title line (first line starting with #)
    # Pattern: Title line, then blank line or metadata lines
    lines = content.split('\n')

    # Find the title line (first line starting with # Task:)
    title_idx = -1
    for i, line in enumerate(lines):
        if line.startswith('# Task:') or line.startswith('#'):
            title_idx = i
            break

    if title_idx == -1:
        print(f"  Warning: No title found in {filepath}")
        return False

    # Find where to insert the background:
    # After title, skip any blank lines, then insert before the first content
    insert_idx = title_idx + 1

    # Skip blank lines after title
    while insert_idx < len(lines) and lines[insert_idx].strip() == '':
        insert_idx += 1

    # Insert the background
    background = BACKGROUNDS[question_type]

    # Build the new content
    new_lines = lines[:insert_idx] + [''] + background.rstrip().split('\n') + [''] + lines[insert_idx:]
    new_content = '\n'.join(new_lines)

    # Clean up any excessive blank lines (more than 2 consecutive)
    new_content = re.sub(r'\n{4,}', '\n\n\n', new_content)

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"  Added background to: {filepath}")
        return True
    except Exception as e:
        print(f"Error writing {filepath}: {e}")
        return False


def process_question_type(question_type: str) -> int:
    """
    Process all questions of a given type.

    Returns the number of files modified.
    """
    type_dir = os.path.join(BASE_DIR, question_type)

    if not os.path.exists(type_dir):
        print(f"Directory not found: {type_dir}")
        return 0

    modified_count = 0

    # List all question directories
    for question_dir in sorted(os.listdir(type_dir)):
        question_path = os.path.join(type_dir, question_dir)
        if not os.path.isdir(question_path):
            continue

        input_file = os.path.join(question_path, "input.txt")
        if not os.path.exists(input_file):
            print(f"  No input.txt found in: {question_path}")
            continue

        if add_background_to_file(input_file, question_type):
            modified_count += 1

    return modified_count


def main():
    print("Adding background sections to LFS questions...\n")

    total_modified = 0

    for question_type in QUESTION_TYPES:
        print(f"\nProcessing {question_type}:")
        print("-" * 50)
        modified = process_question_type(question_type)
        total_modified += modified
        print(f"Modified {modified} files in {question_type}")

    print(f"\n{'=' * 50}")
    print(f"Total files modified: {total_modified}")


if __name__ == "__main__":
    main()
