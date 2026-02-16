#!/usr/bin/env python3
"""
Script to add background sections to data_integrity questions that are missing them.
"""

import os
import re

# Base path for data_integrity questions
BASE_PATH = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/data_integrity"

# Question types that need background sections added
QUESTION_TYPES = [
    "debugging",
    "new_feature_development",
    "performance_modeling",
    "performance_optimizations"
]

# Background text for each question type
BACKGROUNDS = {
    "debugging": """## Background
Data integrity mechanisms are essential for detecting and preventing silent data corruption in storage systems. These mechanisms include checksums (such as CRC-32, Fletcher, and XOR-based checksums), which create mathematical fingerprints of data blocks to verify their integrity on subsequent reads. Common issues in data integrity implementations include byte-order problems across different architectures, uninitialized lookup tables, failure to detect misdirected writes, and improper handling of physical block identifiers. Debugging these issues requires understanding both the mathematical properties of checksums and how they interact with the storage stack.

""",
    "new_feature_development": """## Background
Modern storage systems require comprehensive data integrity protection against various forms of corruption, including bit flips from cosmic rays, firmware bugs, and misdirected writes. Key concepts include end-to-end data protection (from application to disk), T10 DIF (Data Integrity Field) which adds guard tags, application tags, and reference tags to each sector, and self-healing storage that automatically detects and repairs corruption using redundant copies. Building robust data integrity features requires understanding checksum algorithms, storage protocols, and error recovery strategies.

""",
    "performance_modeling": """## Background
Data integrity operations introduce computational and I/O overhead that must be carefully modeled to understand system performance. Checksum computation consumes CPU cycles proportional to data throughput, while disk scrubbing (periodic verification of all stored data) requires substantial sequential read bandwidth. Key performance metrics include CPU utilization for checksum operations, scrub completion time, and the impact of verification on normal I/O operations. Understanding these trade-offs helps in designing systems that balance data safety with performance requirements.

""",
    "performance_optimizations": """## Background
Optimizing data integrity operations is critical for high-performance storage systems. Techniques include hardware-accelerated checksums using CPU instructions like Intel's CRC32 (SSE 4.2), parallel disk scrubbing to reduce verification time, incremental checksumming to avoid recomputing entire blocks, and smart scheduling of integrity operations to minimize impact on production workloads. These optimizations can reduce CPU overhead by 5-10x and scrub times by 3-4x while maintaining the same level of data protection.

"""
}


def has_background_section(content):
    """Check if the content already has a Background section."""
    # Look for ## Background after the title
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if line.startswith('## Background'):
            return True
        # If we hit another ## section before Background, there's no background
        if i > 0 and line.startswith('## ') and not line.startswith('## Background'):
            return False
    return False


def add_background_section(content, background_text):
    """Add a background section after the title."""
    lines = content.split('\n')

    # Find the title line (starts with #)
    title_idx = -1
    for i, line in enumerate(lines):
        if line.startswith('# '):
            title_idx = i
            break

    if title_idx == -1:
        print("  WARNING: No title found!")
        return content

    # Find where to insert (after title, skip any blank lines)
    insert_idx = title_idx + 1
    while insert_idx < len(lines) and lines[insert_idx].strip() == '':
        insert_idx += 1

    # Insert background section
    new_lines = lines[:insert_idx] + ['', background_text] + lines[insert_idx:]

    return '\n'.join(new_lines)


def process_questions(question_type):
    """Process all questions of a given type."""
    type_path = os.path.join(BASE_PATH, question_type)

    if not os.path.exists(type_path):
        print(f"Path does not exist: {type_path}")
        return

    background_text = BACKGROUNDS[question_type]

    # Get all question directories
    questions = sorted([d for d in os.listdir(type_path) if d.startswith('question_')])

    processed = 0
    skipped = 0

    for question_dir in questions:
        input_file = os.path.join(type_path, question_dir, 'input.txt')

        if not os.path.exists(input_file):
            print(f"  Missing: {input_file}")
            continue

        # Read current content
        with open(input_file, 'r') as f:
            content = f.read()

        # Check if background already exists
        if has_background_section(content):
            print(f"  Skipping {question_dir} (already has background)")
            skipped += 1
            continue

        # Add background section
        new_content = add_background_section(content, background_text)

        # Write updated content
        with open(input_file, 'w') as f:
            f.write(new_content)

        print(f"  Updated {question_dir}")
        processed += 1

    return processed, skipped


def main():
    print("Adding background sections to data_integrity questions...")
    print("=" * 60)

    total_processed = 0
    total_skipped = 0

    for question_type in QUESTION_TYPES:
        print(f"\nProcessing {question_type}:")
        print("-" * 40)

        processed, skipped = process_questions(question_type)
        total_processed += processed
        total_skipped += skipped

        print(f"  Summary: {processed} updated, {skipped} skipped")

    print("\n" + "=" * 60)
    print(f"Total: {total_processed} files updated, {total_skipped} files skipped")


if __name__ == "__main__":
    main()
