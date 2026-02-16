#!/usr/bin/env python3
"""
Fix conflicting forward declarations in HEADER_CODE.
Removes function declarations from HEADER_CODE if they conflict with input.txt signatures.
"""

import os
import re
import glob

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"

def get_func_names_from_input(input_txt):
    """Extract function names from input.txt prototypes."""
    # Match function declarations like: return_type func_name(...)
    pattern = r'^\s*(?:void|int|u\d+|s\d+|uint\d+_t|int\d+_t|size_t|ssize_t|bool|char|float|double|long|short|unsigned)\s*\*?\s+(\w+)\s*\('
    matches = re.findall(pattern, input_txt, re.MULTILINE)
    return set(matches)

def remove_conflicting_declarations(evaluate_py, func_names):
    """Remove function declarations from HEADER_CODE that conflict with input.txt."""
    modified = False

    # Pattern to match function declarations in HEADER_CODE
    for func_name in func_names:
        # Match declaration like: uint16_t func_name(...);
        pattern = rf'^[^\n]*\b{func_name}\s*\([^)]*\)\s*;[^\n]*\n'

        if re.search(pattern, evaluate_py, re.MULTILINE):
            # Check if it's in HEADER_CODE section
            header_match = re.search(r'HEADER_CODE\s*=\s*["\']["\']["\'][\s\S]*?["\']["\']["\']', evaluate_py)
            if header_match:
                header_section = header_match.group()
                if func_name in header_section:
                    # Remove the declaration from header
                    new_header = re.sub(pattern, '', header_section, flags=re.MULTILINE)
                    if new_header != header_section:
                        evaluate_py = evaluate_py.replace(header_section, new_header)
                        modified = True
                        print(f"  Removed {func_name} declaration from HEADER_CODE")

    return evaluate_py, modified

def main():
    files_fixed = 0

    for filepath in glob.glob(os.path.join(BASE_DIR, "*/basic_implementation/question_*/evaluate.py")):
        input_path = os.path.join(os.path.dirname(filepath), "input.txt")

        if not os.path.exists(input_path):
            continue

        with open(input_path, 'r') as f:
            input_content = f.read()

        with open(filepath, 'r') as f:
            evaluate_content = f.read()

        # Check if HEADER_CODE exists
        if 'HEADER_CODE' not in evaluate_content:
            continue

        # Get function names from input.txt
        func_names = get_func_names_from_input(input_content)

        if not func_names:
            continue

        new_content, modified = remove_conflicting_declarations(evaluate_content, func_names)

        if modified:
            with open(filepath, 'w') as f:
                f.write(new_content)
            files_fixed += 1
            print(f"Fixed: {filepath}")

    print(f"\nTotal files fixed: {files_fixed}")

if __name__ == "__main__":
    main()
