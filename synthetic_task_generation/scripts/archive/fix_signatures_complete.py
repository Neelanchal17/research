#!/usr/bin/env python3
"""
Complete fix for function signatures:
1. Extract correct types from TEST_HARNESS
2. Add descriptive parameter names
3. Update input.txt with complete, correct signatures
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
    """Extract all typedef struct names and struct names."""
    structs = set()
    # typedef struct { ... } Name;
    for m in re.finditer(r'typedef\s+struct\s*\{[^}]*\}\s*(\w+)\s*;', harness, re.DOTALL):
        structs.add(m.group(1))
    # struct Name { ... }
    for m in re.finditer(r'struct\s+(\w+)\s*\{', harness):
        structs.add(m.group(1))
    return structs

def parse_variable_declarations(harness):
    """Parse all variable declarations to get their types."""
    var_types = {}

    for line in harness.split('\n'):
        line = line.strip()

        # Skip non-declarations
        if not line or line.startswith('//') or line.startswith('#') or line.startswith('/*'):
            continue

        # type *name[] = { -> type **
        m = re.match(r'(\w+)\s*\*\s*(\w+)\s*\[\s*\]\s*=', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' **'
            continue

        # type name[] = { -> type *
        m = re.match(r'(\w+)\s+(\w+)\s*\[\s*\]\s*=', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' *'
            continue

        # type name[N] -> type *
        m = re.match(r'(\w+)\s+(\w+)\s*\[\s*\d+\s*\]', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' *'
            continue

        # type *name;
        m = re.match(r'(\w+)\s*\*\s*(\w+)\s*;', line)
        if m:
            var_types[m.group(2)] = m.group(1) + ' *'
            continue

        # StructType name;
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
    """Extract function calls and their arguments."""
    calls = {}

    # Find main body
    main_match = re.search(r'int\s+main\s*\([^)]*\)\s*\{(.+?)(?:\n\s*return|\n\})', harness, re.DOTALL)
    if not main_match:
        return calls

    main_body = main_match.group(1)

    # Match function calls
    call_pattern = r'(\w+)\s*\(([^;]*?)\)(?:\s*[;,\)]|\s*==|\s*!=|\s*<|\s*>|\s*\{)'

    for m in re.finditer(call_pattern, main_body):
        func_name = m.group(1)
        args_str = m.group(2)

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

def infer_type_from_arg(arg, var_types, struct_types):
    """Infer the type of a parameter from how it's used in a function call."""
    arg = arg.strip()

    # Remove casts
    cast_match = re.match(r'\(([\w\s\*]+)\)\s*(.*)', arg)
    if cast_match:
        return cast_match.group(1).strip()

    # &var -> pointer to var's type
    if arg.startswith('&'):
        var = arg[1:].strip()
        if '[' in var:
            var = var.split('[')[0]
        if var in var_types:
            return var_types[var] + ' *'
        # Check if it might be a struct
        for st in struct_types:
            if st.lower() in var.lower():
                return st + ' *'
        return None

    # *var -> dereference
    if arg.startswith('*'):
        var = arg[1:].strip()
        if var in var_types:
            t = var_types[var]
            if ' **' in t:
                return t.replace(' **', ' *')
            elif ' *' in t:
                return t.replace(' *', '').strip()
        return None

    # Array access var[i]
    if '[' in arg:
        var = arg.split('[')[0].strip()
        if var in var_types:
            t = var_types[var]
            if ' **' in t:
                return t.replace(' **', ' *')
            elif ' *' in t:
                return t.rstrip(' *').strip()
        return None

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
        return None  # Can't determine pointer type from NULL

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

def get_param_name(arg, position, inferred_type):
    """Get a descriptive parameter name from an argument."""
    arg = arg.strip()

    # Remove casts
    if arg.startswith('('):
        paren_end = arg.find(')')
        if paren_end > 0:
            arg = arg[paren_end+1:].strip()

    # &var -> use var name
    if arg.startswith('&'):
        name = arg[1:].strip()
        if '[' in name:
            name = name.split('[')[0]
        return name

    # *var -> use var name
    if arg.startswith('*'):
        return arg[1:].strip()

    # Array access var[i] -> use var name
    if '[' in arg:
        return arg.split('[')[0].strip()

    # Numeric literal
    if re.match(r'^-?\d+', arg):
        # Try to use semantic name based on type
        if inferred_type:
            if 'size' in inferred_type.lower():
                return 'size'
            if 'count' in inferred_type.lower():
                return 'count'
        return 'n' if position == 1 else f'n{position}'

    # Boolean
    if arg in ('true', 'false'):
        return 'flag'

    # String literal
    if arg.startswith('"'):
        return 'path' if 'path' in arg.lower() else 'str'

    # Variable name
    if re.match(r'^\w+$', arg):
        return arg

    # Expression - extract first variable
    parts = re.split(r'[+\-*/&|]', arg)
    if parts:
        name = parts[0].strip()
        if re.match(r'^\w+$', name):
            return name

    return f'arg{position}'

def fix_signatures(question_dir):
    """Fix function signatures in input.txt."""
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

    # Find function prototypes in input.txt
    # Match: return_type func_name(params);
    proto_pattern = r'((?:const\s+)?(?:struct\s+)?(?:\w+)(?:\s*\*)*)\s+(\w+)\s*\(([^)]*)\)\s*;'

    for m in re.finditer(proto_pattern, input_content):
        ret_type = m.group(1).strip()
        func_name = m.group(2).strip()
        old_params_str = m.group(3).strip()
        full_match = m.group(0)

        if func_name not in func_calls:
            continue

        args = func_calls[func_name]

        # Parse existing params
        old_params = []
        if old_params_str:
            for p in old_params_str.split(','):
                p = p.strip()
                if p:
                    old_params.append(p)

        if len(args) != len(old_params):
            # Parameter count mismatch - can't safely fix
            continue

        # Build new params
        new_params = []
        used_names = set()

        for i, (old_param, arg) in enumerate(zip(old_params, args)):
            # Infer type from how argument is used
            inferred_type = infer_type_from_arg(arg, var_types, struct_types)

            # Use inferred type if available, else keep old type
            if inferred_type:
                param_type = inferred_type
            else:
                # Extract type from old param (remove any existing name)
                parts = old_param.split()
                if len(parts) >= 2 and not parts[-1].startswith('*'):
                    # Last word might be a name
                    type_keywords = {'int', 'char', 'void', 'bool', 'size_t', 'double', 'float',
                                    'uint8_t', 'uint16_t', 'uint32_t', 'uint64_t',
                                    'int8_t', 'int16_t', 'int32_t', 'int64_t',
                                    'u8', 'u16', 'u32', 'u64', 'const', 'struct', 'unsigned'}
                    if parts[-1] not in type_keywords and not parts[-1].endswith('_t'):
                        param_type = ' '.join(parts[:-1])
                    else:
                        param_type = old_param
                else:
                    param_type = old_param

            # Get parameter name
            name = get_param_name(arg, i, param_type)

            # Clean up name
            name = re.sub(r'[^a-zA-Z0-9_]', '', name)
            if not name or name[0].isdigit():
                name = f'arg{i}'

            # Ensure unique
            base_name = name
            counter = 1
            while name in used_names:
                counter += 1
                name = f'{base_name}{counter}'
            used_names.add(name)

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

        for q in sorted(questions):
            result = fix_signatures(q)
            if result and result['changes']:
                rel_path = q.replace(BASE_DIR + '/', '')
                for change in result['changes']:
                    total_changes += 1
                files_changed += 1

    print(f"TOTAL: {files_changed} files changed, {total_changes} signatures updated")

if __name__ == '__main__':
    main()
