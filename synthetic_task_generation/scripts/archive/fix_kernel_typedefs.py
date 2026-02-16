#!/usr/bin/env python3
"""
Fix missing kernel type typedefs in evaluate.py files.
Adds typedef definitions after #include statements.
"""

import os
import re
import glob

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"

KERNEL_TYPEDEFS = """
/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
"""

def fix_evaluate_file(filepath):
    """Add kernel typedefs to evaluate.py if missing."""
    with open(filepath, 'r') as f:
        content = f.read()

    # Check if already has typedefs
    if 'typedef uint8_t u8' in content:
        return False

    # Check if it has HEADER_CODE or TEST_HARNESS
    if 'HEADER_CODE' not in content and 'TEST_HARNESS' not in content:
        return False

    # Find the pattern: after includes, before struct/function definitions
    # Look for the first #include in HEADER_CODE or TEST_HARNESS

    # Pattern 1: HEADER_CODE = """ ... #include ... """ style
    pattern1 = r'(HEADER_CODE\s*=\s*["\']["\']["\'][\s\S]*?#include\s*<[^>]+>)'

    # Pattern 2: TEST_HARNESS = ''' #include ... ''' style
    pattern2 = r"(TEST_HARNESS\s*=\s*['\"]['\"]['\"][\s\S]*?#include\s*<[^>]+>(?:\s*#include\s*<[^>]+>)*)"

    modified = False

    # Try to add after includes in TEST_HARNESS
    if 'TEST_HARNESS' in content:
        # Find all includes at the start of TEST_HARNESS
        match = re.search(r"(TEST_HARNESS\s*=\s*['\"]['\"]['\"].*?)(#include\s*<[^>]+>\s*)+", content, re.DOTALL)
        if match:
            # Find the last #include
            includes_section = re.search(r"(TEST_HARNESS\s*=\s*['\"]['\"]['\"].*?(?:#include\s*<[^>]+>\s*)+)", content, re.DOTALL)
            if includes_section:
                end_pos = includes_section.end()
                # Check if we need to add includes for stdint.h
                needs_stdint = '#include <stdint.h>' not in content[:end_pos+100]

                insert_text = ""
                if needs_stdint:
                    insert_text += "#include <stdint.h>\n"
                insert_text += KERNEL_TYPEDEFS

                content = content[:end_pos] + insert_text + content[end_pos:]
                modified = True

    # Try HEADER_CODE if TEST_HARNESS didn't work
    if not modified and 'HEADER_CODE' in content:
        match = re.search(r'(HEADER_CODE\s*=\s*["\']["\']["\'].*?(?:#include\s*<[^>]+>\s*)+)', content, re.DOTALL)
        if match:
            end_pos = match.end()
            needs_stdint = '#include <stdint.h>' not in content[:end_pos+100]

            insert_text = ""
            if needs_stdint:
                insert_text += "#include <stdint.h>\n"
            insert_text += KERNEL_TYPEDEFS

            content = content[:end_pos] + insert_text + content[end_pos:]
            modified = True

    if modified:
        with open(filepath, 'w') as f:
            f.write(content)
        return True

    return False

def main():
    # Find all evaluate.py files missing typedefs
    files_fixed = 0
    files_checked = 0

    for filepath in glob.glob(os.path.join(BASE_DIR, "*/*/question_*/evaluate.py")):
        files_checked += 1

        with open(filepath, 'r') as f:
            content = f.read()

        # Skip if already has typedefs
        if 'typedef uint8_t u8' in content:
            continue

        # Check if input.txt uses kernel types
        input_path = os.path.join(os.path.dirname(filepath), "input.txt")
        if os.path.exists(input_path):
            with open(input_path, 'r') as f:
                input_content = f.read()

            # Check if uses kernel types in function prototypes
            if re.search(r'\b(u8|u16|u32|u64|s8|s16|s32|s64)\b', input_content):
                if fix_evaluate_file(filepath):
                    files_fixed += 1
                    print(f"Fixed: {filepath}")

    print(f"\nChecked {files_checked} files, fixed {files_fixed}")

if __name__ == "__main__":
    main()
