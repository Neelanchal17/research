#!/usr/bin/env python3
"""
Script to remove calculation hints from performance_modeling questions.
Removes:
- C function implementations (bodies that give away formulas)
- Explicit formula lines in Task sections
- Comments like "// Task: Calculate..."

Keeps:
- Background section
- Struct definitions with parameters
- Parameter values in main()
- Task description (first line)
- Expected Answer Format
- Important Guidelines
"""

import os
import re
import glob


def process_c_code_file(filepath, content):
    """Process a file with C code block to remove calculation hints."""
    # Find the code block
    code_match = re.search(r'```c\n(.*?)```', content, re.DOTALL)
    if not code_match:
        return None

    code_block = code_match.group(1)

    # Extract struct definition (typedef struct ... })
    struct_match = re.search(r'(typedef struct \{[^}]+\}\s*\w+;)', code_block, re.DOTALL)
    struct_def = struct_match.group(1) if struct_match else ""

    # Extract main function and clean it up
    main_match = re.search(r'(int main\(\)\s*\{.*?\n\})', code_block, re.DOTALL)
    if main_match:
        main_func = main_match.group(1)
        # Remove "// Task: ..." comments from main
        main_func = re.sub(r'\s*//\s*Task:.*?\n', '\n', main_func)
        # Also remove any lines that are just "return 0;" preceded by blank lines
        main_func = re.sub(r'\n\s*\n(\s*return 0;)', r'\n\1', main_func)
    else:
        main_func = ""

    # Build the new code block with only includes, struct, and main
    new_code_parts = []

    # Keep includes
    includes = re.findall(r'#include\s*<[^>]+>', code_block)
    for inc in includes:
        new_code_parts.append(inc)

    if includes:
        new_code_parts.append("")  # blank line after includes

    if struct_def:
        new_code_parts.append(struct_def)
        new_code_parts.append("")

    if main_func:
        new_code_parts.append(main_func)

    new_code = "\n".join(new_code_parts)

    # Replace the old code block with the new one
    new_content = content[:code_match.start()] + "```c\n" + new_code + "\n```" + content[code_match.end():]

    return new_content


def process_plain_text_file(filepath, content):
    """Process a file without C code block that has formula lines in Task section."""
    # Find and process the Task section to remove formula lines
    # Patterns to remove:
    # - Lines starting with "For AFS:", "For NFS:", formulas like "hit_rate = ..."
    # - Lines containing "=" with formula patterns
    # - Lines like "Total time = ..."
    # - Lines like "- If working_set ..."

    lines = content.split('\n')
    new_lines = []
    in_task_section = False
    task_description_found = False

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Detect Task section
        if stripped == '## Task':
            in_task_section = True
            task_description_found = False
            new_lines.append(line)
            i += 1
            continue

        # Detect end of Task section
        if in_task_section and stripped.startswith('## '):
            in_task_section = False

        if in_task_section:
            # Skip formula lines
            # Patterns: explicit formulas with = that look like calculations
            is_formula_line = False

            # Lines that start with "For X:" and contain formulas
            if re.match(r'^For \w+:', stripped):
                is_formula_line = True
            # Lines that look like equations: "Total time = ..."
            elif re.match(r'^(Total time|Maximum clients|hit_rate|Time|Latency|Throughput|Bandwidth)\s*=', stripped, re.IGNORECASE):
                is_formula_line = True
            # Lines starting with "- If" containing formulas
            elif re.match(r'^-\s*If\s+\w+.*:', stripped) and '=' in line:
                is_formula_line = True
            # Lines that are pure formulas (contain = and look mathematical)
            elif re.match(r'^[a-zA-Z_]+\s*=\s*[^=]+$', stripped) and not stripped.startswith('Provide'):
                is_formula_line = True
            # Lines containing mathematical operations explaining formulas
            elif ('time =' in stripped.lower() or
                  'rate =' in stripped.lower() or
                  '_time =' in stripped.lower() or
                  'clients =' in stripped.lower() or
                  '/ bandwidth' in stripped.lower() or
                  '* RTT' in stripped.lower() or
                  '/ working_set' in stripped.lower()):
                is_formula_line = True
            # "Note: bandwidth is..." conversion hints
            elif stripped.startswith('Note:') and ('=' in stripped or 'Convert' in stripped):
                is_formula_line = True

            if is_formula_line:
                i += 1
                continue

            # Keep the task description line(s)
            if stripped and not task_description_found:
                task_description_found = True

        new_lines.append(line)
        i += 1

    return '\n'.join(new_lines)


def process_file(filepath):
    """Process a single input.txt file to remove calculation hints."""
    with open(filepath, 'r') as f:
        content = f.read()

    # Try C code processing first
    new_content = process_c_code_file(filepath, content)

    if new_content is None:
        # No C code block - process as plain text
        new_content = process_plain_text_file(filepath, content)

    # Write back
    with open(filepath, 'w') as f:
        f.write(new_content)

    return True, "Processed successfully"


def main():
    base_path = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
    pattern = os.path.join(base_path, "*/performance_modeling/*/input.txt")

    files = sorted(glob.glob(pattern))
    total_files = len(files)

    print(f"Found {total_files} files to process")

    processed = 0
    errors = []

    for i, filepath in enumerate(files):
        try:
            success, msg = process_file(filepath)
            if success:
                processed += 1
            else:
                errors.append((filepath, msg))
        except Exception as e:
            errors.append((filepath, str(e)))

        # Report progress every 20 files
        if (i + 1) % 20 == 0:
            print(f"Progress: {i + 1}/{total_files} files processed")

    print(f"\nCompleted: {processed}/{total_files} files processed successfully")

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for path, msg in errors:
            print(f"  {path}: {msg}")


if __name__ == "__main__":
    main()
