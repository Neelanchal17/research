#!/usr/bin/env python3
"""
Add descriptive parameter names to function signatures in input.txt.
More careful version that preserves original types and uses semantic names.
"""

import os
import re
import glob

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"

def extract_harness(evaluate_content):
    """Extract TEST_HARNESS code."""
    harness_match = re.search(r"TEST_HARNESS\s*=\s*'''(.+?)'''", evaluate_content, re.DOTALL)
    if not harness_match:
        harness_match = re.search(r'TEST_HARNESS\s*=\s*"""(.+?)"""', evaluate_content, re.DOTALL)
    if not harness_match:
        return None
    return harness_match.group(1)

def extract_function_calls(harness):
    """Extract function calls and their argument variable names."""
    calls = {}

    # Find main function body
    main_match = re.search(r'int\s+main\s*\([^)]*\)\s*\{(.+?)(?:\n\s*return|\n\})', harness, re.DOTALL)
    if not main_match:
        return calls

    main_body = main_match.group(1)

    # Match function calls
    call_pattern = r'(\w+)\s*\(([^;]*?)\)(?:\s*[;,\)]|\s*==|\s*!=|\s*<|\s*>|\s*\{)'

    for m in re.finditer(call_pattern, main_body):
        func_name = m.group(1)
        args_str = m.group(2)

        # Skip standard functions
        if func_name in ('printf', 'memcpy', 'memset', 'memcmp', 'malloc', 'free',
                         'strlen', 'strcmp', 'strcpy', 'strncpy', 'if', 'while', 'for',
                         'sizeof', 'assert', 'fprintf', 'sprintf', 'snprintf'):
            continue

        # Parse arguments
        args = []
        depth = 0
        current = ''
        for c in args_str:
            if c in '([':
                depth += 1
                current += c
            elif c in ')]':
                depth -= 1
                current += c
            elif c == ',' and depth == 0:
                if current.strip():
                    args.append(current.strip())
                current = ''
            else:
                current += c
        if current.strip():
            args.append(current.strip())

        if func_name not in calls or len(args) > len(calls[func_name]):
            calls[func_name] = args

    return calls

def get_semantic_name(arg, position, existing_type):
    """Get a semantic parameter name from an argument."""
    arg = arg.strip()

    # Remove casts
    if arg.startswith('('):
        paren_end = arg.find(')')
        if paren_end > 0:
            arg = arg[paren_end+1:].strip()

    # Handle &var -> use var name
    if arg.startswith('&'):
        name = arg[1:].strip()
        # Clean up array indices
        if '[' in name:
            name = name.split('[')[0]
        return name

    # Handle *var
    if arg.startswith('*'):
        name = arg[1:].strip()
        return name

    # Handle array access var[i]
    if '[' in arg:
        name = arg.split('[')[0].strip()
        return name

    # Numeric literal - infer from type
    if re.match(r'^-?\d+$', arg) or re.match(r'^0x[0-9a-fA-F]+$', arg):
        # Try to infer from type
        if 'size' in existing_type.lower() or existing_type == 'size_t':
            return 'size'
        if 'block' in existing_type.lower():
            return 'block_num'
        # Common names based on position
        common = ['n', 'count', 'index', 'num', 'value', 'block_num']
        return common[min(position, len(common)-1)]

    if re.match(r'^-?\d+\.\d+$', arg):
        return 'value'

    # Boolean
    if arg in ('true', 'false'):
        return 'flag'

    # NULL
    if arg == 'NULL':
        return 'ptr'

    # sizeof
    if arg.startswith('sizeof'):
        return 'size'

    # String literal
    if arg.startswith('"'):
        return 'str'

    # Variable name - clean it up
    if re.match(r'^\w+$', arg):
        # Remove common prefixes
        name = arg
        for prefix in ['test_', 'expected_', 'out_', 'in_']:
            if name.startswith(prefix):
                name = name[len(prefix):]
        return name if name else arg

    # Expression
    parts = re.split(r'[+\-*/&|]', arg)
    if parts:
        name = parts[0].strip()
        if re.match(r'^\w+$', name):
            return name

    return f'param{position}'

def update_input_txt(question_dir):
    """Update input.txt with parameter names in signatures."""
    evaluate_path = os.path.join(question_dir, 'evaluate.py')
    input_path = os.path.join(question_dir, 'input.txt')

    if not os.path.exists(evaluate_path) or not os.path.exists(input_path):
        return None

    with open(evaluate_path, 'r') as f:
        eval_content = f.read()

    with open(input_path, 'r') as f:
        input_content = f.read()

    harness = extract_harness(eval_content)
    if not harness:
        return None

    func_calls = extract_function_calls(harness)
    if not func_calls:
        return None

    changes = []
    new_content = input_content

    # Find existing prototypes in input.txt
    # Match: return_type func_name(params);
    proto_pattern = r'((?:const\s+)?(?:struct\s+)?\w+(?:\s*\*)*)\s+(\w+)\s*\(([^)]*)\)\s*;'

    for m in re.finditer(proto_pattern, input_content):
        ret_type = m.group(1).strip()
        func_name = m.group(2).strip()
        old_params = m.group(3).strip()
        full_match = m.group(0)

        if func_name not in func_calls:
            continue

        # Parse existing params to check if they have names
        existing_params = []
        if old_params:
            for p in old_params.split(','):
                p = p.strip()
                if not p:
                    continue
                existing_params.append(p)

        # Check if already has good parameter names
        has_good_names = True
        for p in existing_params:
            # Split into type and name parts
            parts = p.split()
            if not parts:
                has_good_names = False
                break
            # Check if last word is a name (not part of type)
            last = parts[-1].lstrip('*')
            type_words = {'int', 'char', 'void', 'bool', 'size_t', 'double', 'float',
                         'uint8_t', 'uint16_t', 'uint32_t', 'uint64_t',
                         'int8_t', 'int16_t', 'int32_t', 'int64_t',
                         'u8', 'u16', 'u32', 'u64', 's8', 's16', 's32', 's64',
                         'umode_t', 'loff_t', 'pid_t', 'const', 'struct', 'unsigned', 'signed'}
            if not last or last in type_words or last.endswith('_t') and len(last) < 4:
                has_good_names = False
                break
            # Also check if it looks like just a type with pointer
            if re.match(r'^\w+\s*\*+$', p.strip()):
                has_good_names = False
                break

        if has_good_names:
            continue  # Already has parameter names

        # Get arguments from function calls
        args = func_calls[func_name]

        if len(args) != len(existing_params):
            continue  # Mismatch, skip

        # Generate new params with names
        new_params = []
        used_names = set()
        for i, (param, arg) in enumerate(zip(existing_params, args)):
            # Extract type from existing param
            param_type = param.strip()

            # Get semantic name from the argument
            name = get_semantic_name(arg, i, param_type)

            # Ensure unique name
            base_name = name
            counter = 1
            while name in used_names:
                counter += 1
                name = f'{base_name}{counter}'
            used_names.add(name)

            # Clean up name
            name = re.sub(r'[^a-zA-Z0-9_]', '', name)
            if not name or name[0].isdigit():
                name = f'param{i}'

            new_params.append(f'{param_type} {name}')

        new_sig = f'{ret_type} {func_name}({", ".join(new_params)});'

        if new_sig != full_match:
            changes.append({
                'old': full_match,
                'new': new_sig,
                'func': func_name
            })
            new_content = new_content.replace(full_match, new_sig)

    if changes:
        with open(input_path, 'w') as f:
            f.write(new_content)

    return {
        'path': question_dir,
        'changes': changes
    }

def main():
    # Find all questions across all types
    question_types = [
        "basic_implementation",
        "debugging",
        "new_feature_development",
        "performance_modeling",
        "performance_optimizations"
    ]

    total_changes = 0
    files_changed = 0

    for q_type in question_types:
        questions = glob.glob(os.path.join(BASE_DIR, f"*/{q_type}/question_*/"))

        type_changes = 0
        type_files = 0

        for q in sorted(questions):
            result = update_input_txt(q)
            if result and result['changes']:
                rel_path = q.replace(BASE_DIR + '/', '')
                print(f"\n{rel_path}:")

                for change in result['changes']:
                    print(f"  {change['func']}:")
                    old_disp = change['old'][:80] + '...' if len(change['old']) > 80 else change['old']
                    new_disp = change['new'][:80] + '...' if len(change['new']) > 80 else change['new']
                    print(f"    OLD: {old_disp}")
                    print(f"    NEW: {new_disp}")
                    type_changes += 1

                type_files += 1

        if type_changes > 0:
            print(f"\n--- {q_type}: {type_files} files, {type_changes} signatures ---")

        total_changes += type_changes
        files_changed += type_files

    print(f"\n{'='*70}")
    print(f"TOTAL: {files_changed} files changed, {total_changes} signatures updated")

if __name__ == '__main__':
    main()
