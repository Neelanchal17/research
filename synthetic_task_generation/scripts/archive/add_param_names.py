#!/usr/bin/env python3
"""
Add descriptive parameter names to function signatures in input.txt.
Extracts parameter names from TEST_HARNESS function calls.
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

def get_struct_types(harness):
    """Extract all typedef struct names."""
    structs = set()
    for m in re.finditer(r'typedef\s+struct\s*\{[^}]*\}\s*(\w+)\s*;', harness, re.DOTALL):
        structs.add(m.group(1))
    for m in re.finditer(r'typedef\s+struct\s+(\w+)\s*\{', harness):
        structs.add(m.group(1))
    # Also look for struct definitions without typedef
    for m in re.finditer(r'struct\s+(\w+)\s*\{', harness):
        structs.add(m.group(1))
    return structs

def parse_variable_declarations(harness):
    """Parse variable declarations to get their types."""
    var_types = {}

    lines = harness.split('\n')
    for line in lines:
        line = line.strip()

        # Skip non-declarations
        if not line or line.startswith('//') or line.startswith('#') or line.startswith('/*'):
            continue
        if any(line.startswith(x) for x in ['if', 'for', 'while', 'switch', 'return', 'printf', '{', '}']):
            continue

        # type *name[] = {
        m = re.match(r'(\w+)\s*\*\s*(\w+)\s*\[\s*\]\s*=', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' **'
            continue

        # type name[] = {
        m = re.match(r'(\w+)\s+(\w+)\s*\[\s*\]\s*=', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' *'
            continue

        # type name[N]
        m = re.match(r'(\w+)\s+(\w+)\s*\[\s*\d+\s*\]', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' *'
            continue

        # type *name;
        m = re.match(r'(\w+)\s*\*\s*(\w+)\s*;', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' *'
            continue

        # type name;
        m = re.match(r'(\w+)\s+(\w+)\s*;', line)
        if m:
            var_types[m.group(2)] = m.group(1)
            continue

        # type name = value;
        m = re.match(r'(\w+)\s+(\w+)\s*=', line)
        if m:
            var_types[m.group(2)] = m.group(1)
            continue

    return var_types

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

def infer_param_name(arg, var_types, position):
    """Infer a descriptive parameter name from an argument."""
    arg = arg.strip()

    # Remove casts
    cast_match = re.match(r'\([\w\s\*]+\)\s*(.*)', arg)
    if cast_match:
        arg = cast_match.group(1).strip()

    # &var -> use var name with _ptr suffix or similar
    if arg.startswith('&'):
        var = arg[1:].strip()
        # If it's a struct pointer, just use the var name
        if var in var_types:
            return var
        return var

    # *var -> dereference, use var name
    if arg.startswith('*'):
        var = arg[1:].strip()
        return var

    # Array access var[i] -> use var name
    if '[' in arg:
        var = arg.split('[')[0].strip()
        return var

    # Numeric literal -> use generic name based on position
    if re.match(r'^-?\d+$', arg) or re.match(r'^0x[0-9a-fA-F]+$', arg):
        common_names = ['n', 'size', 'count', 'index', 'num', 'value', 'block_num', 'offset']
        return common_names[position % len(common_names)]

    if re.match(r'^-?\d+\.\d+$', arg):
        return 'value'

    # Boolean
    if arg in ('true', 'false'):
        return 'flag'

    # NULL
    if arg == 'NULL':
        return 'ptr'

    # sizeof expression
    if arg.startswith('sizeof'):
        return 'size'

    # String literal
    if arg.startswith('"'):
        return 'str'

    # Variable name - use it directly
    if re.match(r'^\w+$', arg):
        return arg

    # Expression - try to extract a meaningful name
    # e.g., arr + offset -> arr
    parts = re.split(r'[+\-*/]', arg)
    if parts:
        name = parts[0].strip()
        if re.match(r'^\w+$', name):
            return name

    return f'param{position}'

def infer_param_type(arg, var_types, struct_types):
    """Infer the type of a parameter from the argument."""
    arg = arg.strip()

    # Remove casts but capture the cast type
    cast_match = re.match(r'\(([\w\s\*]+)\)\s*(.*)', arg)
    if cast_match:
        return cast_match.group(1).strip()

    # &var -> pointer to var's type
    if arg.startswith('&'):
        var = arg[1:].strip()
        if var in var_types:
            base_type = var_types[var]
            return base_type + ' *'
        return 'void *'

    # *var -> dereference
    if arg.startswith('*'):
        var = arg[1:].strip()
        if var in var_types:
            t = var_types[var]
            if t.endswith(' **'):
                return t.replace(' **', ' *')
            elif t.endswith(' *'):
                return t.replace(' *', '').strip()
        return 'void'

    # Array access var[i]
    if '[' in arg:
        var = arg.split('[')[0].strip()
        if var in var_types:
            t = var_types[var]
            if ' **' in t:
                return t.replace(' **', ' *')
            elif ' *' in t:
                return t.rstrip(' *').strip()
        return 'void'

    # Numeric literals
    if re.match(r'^-?\d+$', arg) or re.match(r'^0x[0-9a-fA-F]+$', arg):
        return 'int'
    if re.match(r'^-?\d+\.\d+$', arg):
        return 'double'

    # Boolean
    if arg in ('true', 'false'):
        return 'bool'

    # NULL
    if arg == 'NULL':
        return 'void *'

    # sizeof
    if arg.startswith('sizeof'):
        return 'size_t'

    # String literal
    if arg.startswith('"'):
        return 'const char *'

    # Variable lookup
    if arg in var_types:
        return var_types[arg]

    return None

def generate_signature(func_name, args, var_types, struct_types, existing_ret_type):
    """Generate a complete function signature with parameter names."""
    params = []

    for i, arg in enumerate(args):
        param_type = infer_param_type(arg, var_types, struct_types)
        param_name = infer_param_name(arg, var_types, i)

        if param_type is None:
            param_type = 'int'  # default fallback

        # Clean up param name
        param_name = re.sub(r'[^a-zA-Z0-9_]', '', param_name)
        if not param_name or param_name[0].isdigit():
            param_name = f'param{i}'

        # Handle special cases
        if 'out' in param_name.lower() or 'result' in param_name.lower() or 'reconstructed' in param_name.lower():
            if not param_name.endswith('_out'):
                param_name = param_name + '_out'

        params.append(f'{param_type} {param_name}')

    return f'{existing_ret_type} {func_name}({", ".join(params)});'

def update_input_txt(question_dir, dry_run=False):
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

    struct_types = get_struct_types(harness)
    var_types = parse_variable_declarations(harness)
    func_calls = extract_function_calls(harness)

    if not func_calls:
        return None

    changes = []
    new_content = input_content

    # Find existing prototypes in input.txt
    proto_pattern = r'((?:const\s+)?(?:struct\s+)?\w+(?:\s*\*)*)\s+(\w+)\s*\(([^)]*)\)\s*;'

    for m in re.finditer(proto_pattern, input_content):
        ret_type = m.group(1).strip()
        func_name = m.group(2).strip()
        old_params = m.group(3).strip()
        full_match = m.group(0)

        if func_name not in func_calls:
            continue

        # Check if already has parameter names (not just types)
        # Heuristic: if params contain words that aren't types, it has names
        has_names = False
        if old_params:
            # Split params and check each
            for p in old_params.split(','):
                p = p.strip()
                if not p:
                    continue
                # Check if there's a word after the type that's a name
                parts = p.split()
                if len(parts) >= 2:
                    last_part = parts[-1].rstrip('*')
                    if last_part and not last_part.startswith('*'):
                        # Check if it's not a type keyword
                        type_keywords = {'int', 'char', 'void', 'bool', 'size_t', 'double', 'float',
                                        'uint8_t', 'uint16_t', 'uint32_t', 'uint64_t',
                                        'int8_t', 'int16_t', 'int32_t', 'int64_t',
                                        'u8', 'u16', 'u32', 'u64', 's8', 's16', 's32', 's64',
                                        'umode_t', 'loff_t', 'pid_t', 'const', 'struct'}
                        if last_part not in type_keywords and not last_part.endswith('_t'):
                            has_names = True
                            break

        if has_names:
            continue  # Already has parameter names

        # Generate new signature
        args = func_calls[func_name]
        new_sig = generate_signature(func_name, args, var_types, struct_types, ret_type)

        if new_sig != full_match:
            changes.append({
                'old': full_match,
                'new': new_sig,
                'func': func_name
            })
            new_content = new_content.replace(full_match, new_sig)

    if changes and not dry_run:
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
        "basic_understanding",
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
                    # Truncate long signatures for display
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
