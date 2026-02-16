#!/usr/bin/env python3
"""
Fix function parameter types in input.txt by analyzing TEST_HARNESS function calls
and variable declarations.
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

def parse_variable_types(harness):
    """Parse all variable declarations to build a type map."""
    types = {}

    # Struct variable: StructName varname;
    for m in re.finditer(r'^\s*(\w+)\s+(\w+)\s*;', harness, re.MULTILINE):
        types[m.group(2)] = m.group(1)

    # Pointer: type *varname;
    for m in re.finditer(r'^\s*(\w+)\s*\*\s*(\w+)\s*;', harness, re.MULTILINE):
        types[m.group(2)] = m.group(1) + ' *'

    # Array: type varname[size];
    for m in re.finditer(r'^\s*(\w+)\s+(\w+)\s*\[\s*\d*\s*\]', harness, re.MULTILINE):
        types[m.group(2)] = m.group(1) + ' *'  # Array decays to pointer

    # Pointer array: type *varname[] = {...}
    for m in re.finditer(r'^\s*(\w+)\s*\*\s*(\w+)\s*\[\s*\]', harness, re.MULTILINE):
        types[m.group(2)] = m.group(1) + ' **'  # Array of pointers

    # With initialization: type varname[] = {...}
    for m in re.finditer(r'^\s*(\w+)\s+(\w+)\s*\[\s*\]\s*=', harness, re.MULTILINE):
        types[m.group(2)] = m.group(1) + ' *'

    # With initialization: type *varname[] = {...}
    for m in re.finditer(r'^\s*(\w+)\s*\*\s*(\w+)\s*\[\s*\]\s*=', harness, re.MULTILINE):
        types[m.group(2)] = m.group(1) + ' **'

    return types

def get_arg_type(arg, var_types):
    """Determine the type of a function argument."""
    arg = arg.strip()

    # &var -> pointer to var's type
    if arg.startswith('&'):
        var = arg[1:].strip()
        if var in var_types:
            return var_types[var] + ' *'
        return 'void *'

    # *var -> dereference
    if arg.startswith('*'):
        var = arg[1:].strip()
        if var in var_types:
            t = var_types[var]
            if t.endswith('*'):
                return t[:-1].strip()
        return 'void'

    # Array access var[i]
    if '[' in arg:
        var = arg.split('[')[0].strip()
        if var in var_types:
            t = var_types[var]
            if '**' in t:
                return t.replace('**', '*')
            elif '*' in t:
                return t.replace(' *', '').replace('*', '')
        return 'void'

    # Numeric literal
    if re.match(r'^-?\d+(\.\d+)?$', arg) or re.match(r'^0x[0-9a-fA-F]+$', arg):
        if '.' in arg:
            return 'double'
        return 'int'

    # String literal
    if arg.startswith('"'):
        return 'const char *'

    # Boolean
    if arg in ('true', 'false'):
        return 'bool'

    # NULL
    if arg == 'NULL':
        return 'void *'

    # sizeof expression
    if arg.startswith('sizeof'):
        return 'size_t'

    # Variable lookup
    if arg in var_types:
        return var_types[arg]

    # Cast expression
    cast_match = re.match(r'\((\w+(?:\s*\*)*)\)', arg)
    if cast_match:
        return cast_match.group(1)

    return 'unknown'

def parse_function_calls(harness, var_types):
    """Extract function calls and their argument types."""
    calls = {}

    # Match function calls: func_name(arg1, arg2, ...)
    # Need to handle nested parentheses in arguments
    call_pattern = r'(\w+)\s*\(([^;]*)\)\s*[;,)]'

    for m in re.finditer(call_pattern, harness):
        func_name = m.group(1)
        args_str = m.group(2)

        # Skip standard C functions
        if func_name in ('printf', 'memcpy', 'memset', 'memcmp', 'malloc', 'free',
                          'strlen', 'strcmp', 'strcpy', 'if', 'while', 'for', 'sizeof'):
            continue

        # Parse arguments
        args = []
        depth = 0
        current = ''
        for c in args_str:
            if c == '(' or c == '[':
                depth += 1
                current += c
            elif c == ')' or c == ']':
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

        # Determine argument types
        arg_types = [get_arg_type(arg, var_types) for arg in args]

        if func_name not in calls:
            calls[func_name] = []
        calls[func_name].append(arg_types)

    return calls

def infer_function_signature(calls_list):
    """Infer the most likely function signature from multiple calls."""
    if not calls_list:
        return None

    # Use the call with the most arguments
    best_call = max(calls_list, key=len)

    # For each position, pick the most specific type
    params = []
    for i, t in enumerate(best_call):
        if t == 'unknown':
            # Try to find a known type from other calls
            for call in calls_list:
                if i < len(call) and call[i] != 'unknown':
                    t = call[i]
                    break
        params.append(t)

    return params

def fix_input_signatures(question_dir, dry_run=True):
    """Fix function signatures in input.txt based on TEST_HARNESS analysis."""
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

    var_types = parse_variable_types(harness)
    func_calls = parse_function_calls(harness, var_types)

    # Extract existing signatures from input.txt
    sig_pattern = r'((?:const\s+)?(?:struct\s+)?\w+(?:\s*\*)*)\s+(\w+)\s*\(([^)]*)\)\s*;'
    existing_sigs = {}
    for m in re.finditer(sig_pattern, input_content):
        ret_type = m.group(1).strip()
        func_name = m.group(2).strip()
        params = m.group(3).strip()
        existing_sigs[func_name] = {
            'ret': ret_type,
            'params': params,
            'full_match': m.group(0)
        }

    # Check for mismatches
    fixes = []
    for func_name, calls in func_calls.items():
        if func_name not in existing_sigs:
            continue

        inferred_params = infer_function_signature(calls)
        if not inferred_params:
            continue

        existing = existing_sigs[func_name]

        # Parse existing params
        existing_param_types = []
        for p in existing['params'].split(','):
            p = p.strip()
            if not p:
                continue
            # Extract type (remove param name if present)
            parts = p.rsplit(' ', 1)
            if len(parts) > 1 and not parts[1].startswith('*'):
                t = parts[0]
            else:
                t = p
            # Normalize
            t = re.sub(r'\s+', ' ', t).strip()
            existing_param_types.append(t)

        # Compare
        if len(existing_param_types) != len(inferred_params):
            fixes.append({
                'func': func_name,
                'existing': existing_param_types,
                'inferred': inferred_params,
                'full_match': existing['full_match'],
                'ret': existing['ret']
            })
        else:
            for i, (e, inf) in enumerate(zip(existing_param_types, inferred_params)):
                e_norm = e.replace(' ', '')
                inf_norm = inf.replace(' ', '')
                if e_norm != inf_norm and inf != 'unknown':
                    fixes.append({
                        'func': func_name,
                        'existing': existing_param_types,
                        'inferred': inferred_params,
                        'full_match': existing['full_match'],
                        'ret': existing['ret']
                    })
                    break

    return {
        'path': question_dir,
        'fixes': fixes,
        'var_types': var_types,
        'func_calls': {k: v[0] if v else [] for k, v in func_calls.items()}
    }

def main():
    questions = glob.glob(os.path.join(BASE_DIR, "*/basic_implementation/question_*/"))

    all_fixes = []
    for q in sorted(questions):
        result = fix_input_signatures(q)
        if result and result['fixes']:
            all_fixes.append(result)
            rel_path = q.replace(BASE_DIR + '/', '')
            print(f"\n{rel_path}:")
            for fix in result['fixes']:
                print(f"  {fix['func']}:")
                print(f"    EXISTING:  {fix['existing']}")
                print(f"    INFERRED:  {fix['inferred']}")

    print(f"\n{'='*70}")
    print(f"Questions with parameter type issues: {len(all_fixes)}")
    print(f"Total functions needing fixes: {sum(len(r['fixes']) for r in all_fixes)}")

if __name__ == '__main__':
    main()
