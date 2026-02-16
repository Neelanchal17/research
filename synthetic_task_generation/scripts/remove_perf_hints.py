#!/usr/bin/env python3
"""
Remove calculation hints from performance modeling questions.
- Remove ## System Code sections entirely
- Remove explicit formula lines from ## Task sections
- Keep Background, Parameters, Expected Answer Format, Guidelines
"""

import os
import re
import glob

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"

def remove_system_code_section(content):
    """Remove the ## System Code section and its content."""
    # Pattern to match ## System Code section until next ## or end
    pattern = r'## System Code\s*\n```c[\s\S]*?```\s*\n?'
    content = re.sub(pattern, '', content)
    return content

def remove_formula_lines(content):
    """Remove explicit formula lines like 'Total time = num_clients * ...'"""
    lines = content.split('\n')
    filtered = []
    for line in lines:
        # Skip lines that look like formulas
        if re.match(r'^\s*(Total|Result|Answer|Time|Size|Rate|Overhead|Bandwidth|Latency|Throughput|hit_rate|Cache|Write|Read)[\s_]*(time|size|rate|overhead|bandwidth|latency)?[\s]*=\s*\w+', line, re.IGNORECASE):
            continue
        # Skip lines like "Use the formula:" or "Formula:"
        if re.match(r'^\s*(Use the |The )?[Ff]ormula:?\s*$', line):
            continue
        filtered.append(line)
    return '\n'.join(filtered)

def remove_task_comment_in_code(content):
    """Remove // Task: comments that give hints."""
    content = re.sub(r'\s*//\s*Task:.*\n', '\n', content)
    return content

def clean_extra_blank_lines(content):
    """Remove excessive blank lines."""
    content = re.sub(r'\n{3,}', '\n\n', content)
    return content.strip() + '\n'

def process_file(filepath):
    """Process a single input.txt file."""
    with open(filepath, 'r') as f:
        content = f.read()

    original = content

    # Remove system code section
    content = remove_system_code_section(content)

    # Remove formula lines
    content = remove_formula_lines(content)

    # Remove task comments
    content = remove_task_comment_in_code(content)

    # Clean up
    content = clean_extra_blank_lines(content)

    # Check if anything changed
    if content != original:
        with open(filepath, 'w') as f:
            f.write(content)
        return True
    return False

def main():
    pattern = os.path.join(BASE_DIR, "*/performance_modeling/*/input.txt")
    files = glob.glob(pattern)

    modified = 0
    for f in files:
        if process_file(f):
            modified += 1
            print(f"Modified: {f.replace(BASE_DIR + '/', '')}")

    print(f"\nTotal: {len(files)} files, {modified} modified")

if __name__ == "__main__":
    main()
