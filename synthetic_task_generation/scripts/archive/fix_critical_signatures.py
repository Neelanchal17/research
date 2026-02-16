#!/usr/bin/env python3
"""
Fix critical function signature issues where parameter types are fundamentally wrong.
Extracts correct signatures directly from TEST_HARNESS by parsing variable declarations
and function call patterns more carefully.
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
    return structs

def parse_declarations(harness, struct_types):
    """Parse all variable declarations with their full types."""
    types = {}

    lines = harness.split('\n')
    for line in lines:
        line = line.strip()

        # Skip comments, preprocessor, control statements
        if line.startswith('//') or line.startswith('#') or line.startswith('/*'):
            continue
        if any(line.startswith(x) for x in ['if', 'for', 'while', 'switch', 'return', 'printf', '{', '}']):
            continue

        # Match: type *name[] = {
        m = re.match(r'(\w+)\s*\*\s*(\w+)\s*\[\s*\]\s*=', line)
        if m:
            types[m.group(2)] = m.group(1) + ' **'
            continue

        # Match: type name[] = {
        m = re.match(r'(\w+)\s+(\w+)\s*\[\s*\]\s*=', line)
        if m:
            types[m.group(2)] = m.group(1) + ' *'
            continue

        # Match: type name[N] = {
        m = re.match(r'(\w+)\s+(\w+)\s*\[\s*\d+\s*\]\s*=?', line)
        if m:
            types[m.group(2)] = m.group(1) + ' *'
            continue

        # Match: type *name;
        m = re.match(r'(\w+)\s*\*\s*(\w+)\s*;', line)
        if m:
            types[m.group(2)] = m.group(1) + ' *'
            continue

        # Match: StructType name;
        m = re.match(r'(\w+)\s+(\w+)\s*;', line)
        if m and m.group(1) in struct_types:
            types[m.group(2)] = m.group(1)
            continue

        # Match: int/bool/etc name = value;
        m = re.match(r'(int|bool|size_t|u8|u16|u32|u64|double|float)\s+(\w+)\s*=', line)
        if m:
            types[m.group(2)] = m.group(1)
            continue

    return types

def infer_arg_type(arg, var_types, struct_types):
    """Infer the type of an argument in a function call."""
    arg = arg.strip()

    # Remove casts
    cast_match = re.match(r'\([\w\s\*]+\)\s*(.*)', arg)
    if cast_match:
        arg = cast_match.group(1).strip()

    # &var -> pointer to var's type
    if arg.startswith('&'):
        var = arg[1:].strip()
        if var in var_types:
            return var_types[var] + ' *'
        # Check if it's a struct type
        for st in struct_types:
            if var.startswith(st.lower()[:3]):  # heuristic
                return st + ' *'
        return None

    # *var -> dereference
    if arg.startswith('*'):
        var = arg[1:].strip()
        if var in var_types:
            t = var_types[var]
            if t.endswith(' **'):
                return t.replace(' **', ' *')
            elif t.endswith(' *'):
                return t.replace(' *', '')
        return None

    # Array access var[i]
    if '[' in arg:
        var = arg.split('[')[0].strip()
        if var in var_types:
            t = var_types[var]
            if ' **' in t:
                return t.replace(' **', ' *')
            elif ' *' in t:
                return t.rstrip(' *')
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

def extract_function_signatures(harness, struct_types, var_types):
    """Extract function call signatures from harness."""
    signatures = {}

    # Find all function calls in main()
    main_match = re.search(r'int\s+main\s*\([^)]*\)\s*\{(.+?)\n\s*return', harness, re.DOTALL)
    if not main_match:
        main_match = re.search(r'int\s+main\s*\([^)]*\)\s*\{(.+)\}', harness, re.DOTALL)
    if not main_match:
        return signatures

    main_body = main_match.group(1)

    # Match function calls: func(args)
    call_pattern = r'(\w+)\s*\(([^;]*?)\)(?:\s*[;,\)]|\s*==|\s*!=|\s*<|\s*>)'

    for m in re.finditer(call_pattern, main_body):
        func_name = m.group(1)
        args_str = m.group(2)

        # Skip standard functions
        if func_name in ('printf', 'memcpy', 'memset', 'memcmp', 'malloc', 'free',
                         'strlen', 'strcmp', 'strcpy', 'if', 'while', 'for', 'sizeof',
                         'assert', 'fprintf', 'sprintf'):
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

        # Infer types
        arg_types = []
        for arg in args:
            t = infer_arg_type(arg, var_types, struct_types)
            arg_types.append(t if t else 'unknown')

        if func_name not in signatures:
            signatures[func_name] = arg_types
        else:
            # Merge with existing - prefer non-unknown types
            existing = signatures[func_name]
            if len(arg_types) == len(existing):
                for i in range(len(arg_types)):
                    if existing[i] == 'unknown' and arg_types[i] != 'unknown':
                        existing[i] = arg_types[i]

    return signatures

def update_input_txt(question_dir):
    """Update input.txt with correct signatures."""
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
    var_types = parse_declarations(harness, struct_types)
    func_sigs = extract_function_signatures(harness, struct_types, var_types)

    # Find prototypes in input.txt
    changes = []

    for func_name, inferred_types in func_sigs.items():
        if 'unknown' in inferred_types:
            continue

        # Find this function's prototype in input.txt
        proto_pattern = rf'((?:const\s+)?(?:struct\s+)?\w+(?:\s*\*)*)\s+{func_name}\s*\(([^)]*)\)\s*;'

        for m in re.finditer(proto_pattern, input_content):
            ret_type = m.group(1).strip()
            params_str = m.group(2).strip()
            full_match = m.group(0)

            # Parse existing params
            existing_types = []
            if params_str:
                for p in params_str.split(','):
                    p = p.strip()
                    if not p:
                        continue
                    # Remove param name to get just the type
                    parts = p.rsplit(None, 1)
                    if len(parts) > 1:
                        # Check if last part looks like a param name (not a pointer/type)
                        if not parts[1].startswith('*') and not parts[1] in ('int', 'bool', 'void', 'size_t'):
                            existing_types.append(parts[0])
                        else:
                            existing_types.append(p)
                    else:
                        existing_types.append(p)

            # Compare
            if len(existing_types) != len(inferred_types):
                # Different number of params - significant issue
                new_params = ', '.join(inferred_types)
                new_proto = f"{ret_type} {func_name}({new_params});"
                changes.append({
                    'old': full_match,
                    'new': new_proto,
                    'func': func_name,
                    'reason': 'param_count'
                })
            else:
                # Check for type mismatches
                mismatch = False
                for i, (e, inf) in enumerate(zip(existing_types, inferred_types)):
                    e_norm = e.replace(' ', '').replace('const', '').strip()
                    inf_norm = inf.replace(' ', '').replace('const', '').strip()

                    # Significant mismatches:
                    # int vs pointer
                    if e_norm == 'int' and ('*' in inf_norm):
                        mismatch = True
                        break
                    # pointer vs int
                    if ('*' not in e_norm and e_norm not in ('int', 'bool', 'size_t', 'double', 'float')) and inf_norm == 'int':
                        # e is like StructType but inferred is int - likely fine (struct pointer first param)
                        pass
                    # double vs int
                    if e_norm == 'int' and inf_norm == 'double':
                        mismatch = True
                        break
                    # size_t vs int is generally acceptable
                    # Check pointer depth mismatch
                    e_ptrs = e_norm.count('*')
                    inf_ptrs = inf_norm.count('*')
                    if abs(e_ptrs - inf_ptrs) > 0 and e_ptrs > 0 or inf_ptrs > 0:
                        if e_norm != 'void*' and inf_norm != 'void*':
                            mismatch = True
                            break

                if mismatch:
                    new_params = ', '.join(inferred_types)
                    new_proto = f"{ret_type} {func_name}({new_params});"
                    changes.append({
                        'old': full_match,
                        'new': new_proto,
                        'func': func_name,
                        'reason': 'type_mismatch'
                    })

    return {
        'path': question_dir,
        'changes': changes,
        'func_sigs': func_sigs,
        'var_types': var_types
    }

def main():
    questions = glob.glob(os.path.join(BASE_DIR, "*/basic_implementation/question_*/"))

    total_changes = 0
    files_changed = 0

    for q in sorted(questions):
        result = update_input_txt(q)
        if result and result['changes']:
            rel_path = q.replace(BASE_DIR + '/', '')
            print(f"\n{rel_path}:")

            input_path = os.path.join(q, 'input.txt')
            with open(input_path, 'r') as f:
                content = f.read()

            for change in result['changes']:
                print(f"  {change['func']} ({change['reason']}):")
                print(f"    OLD: {change['old']}")
                print(f"    NEW: {change['new']}")
                content = content.replace(change['old'], change['new'])
                total_changes += 1

            with open(input_path, 'w') as f:
                f.write(content)
            files_changed += 1

    print(f"\n{'='*70}")
    print(f"Files changed: {files_changed}")
    print(f"Total signature fixes: {total_changes}")

if __name__ == '__main__':
    main()
