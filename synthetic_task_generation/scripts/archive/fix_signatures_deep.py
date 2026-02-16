#!/usr/bin/env python3
"""
Deep fix for function signatures: Extract actual parameter types from TEST_HARNESS function calls
and update input.txt with correct signatures.
"""

import os
import re
import glob

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"

def extract_harness_signatures(evaluate_content):
    """Extract function signatures from TEST_HARNESS by analyzing declarations and usage."""
    # Find the TEST_HARNESS section
    harness_match = re.search(r"TEST_HARNESS\s*=\s*'''(.+?)'''", evaluate_content, re.DOTALL)
    if not harness_match:
        harness_match = re.search(r'TEST_HARNESS\s*=\s*"""(.+?)"""', evaluate_content, re.DOTALL)
    if not harness_match:
        return None

    harness = harness_match.group(1)

    # Find all struct definitions
    structs = {}
    struct_pattern = r'typedef\s+struct\s*\{[^}]+\}\s*(\w+);'
    for match in re.finditer(struct_pattern, harness):
        structs[match.group(1)] = True

    # Find function declarations (prototypes) in the harness
    # Look for patterns like: return_type function_name(params);
    proto_pattern = r'^\s*((?:const\s+)?(?:struct\s+)?\w+(?:\s*\*)*)\s+(\w+)\s*\(([^)]*)\)\s*;'
    prototypes = {}
    for line in harness.split('\n'):
        match = re.match(proto_pattern, line.strip())
        if match:
            ret_type = match.group(1).strip()
            func_name = match.group(2).strip()
            params = match.group(3).strip()
            prototypes[func_name] = (ret_type, params)

    # Also look for function implementations to get signatures
    impl_pattern = r'^\s*((?:const\s+)?(?:struct\s+)?\w+(?:\s*\*)*)\s+(\w+)\s*\(([^)]*)\)\s*\{'
    for line in harness.split('\n'):
        match = re.match(impl_pattern, line.strip())
        if match:
            ret_type = match.group(1).strip()
            func_name = match.group(2).strip()
            params = match.group(3).strip()
            if func_name not in prototypes and func_name != 'main':
                prototypes[func_name] = (ret_type, params)

    return prototypes, structs, harness

def get_correct_signatures_from_harness(harness):
    """
    Parse TEST_HARNESS more carefully to get correct function signatures.
    Look at both declarations and how functions are called.
    """
    signatures = {}

    # First, find all variable declarations to understand types
    var_types = {}

    # Look for array declarations like: uint8_t b1[] = ...
    array_decl = r'(\w+(?:\s*\*)*)\s+(\w+)\s*\[\s*\]'
    for match in re.finditer(array_decl, harness):
        var_types[match.group(2)] = match.group(1) + '[]'

    # Look for pointer array declarations like: uint8_t *blocks[] = ...
    ptr_array_decl = r'(\w+)\s*\*\s*(\w+)\s*\[\s*\]'
    for match in re.finditer(ptr_array_decl, harness):
        var_types[match.group(2)] = match.group(1) + ' **'

    # Look for simple variable declarations
    var_decl = r'(\w+(?:\s*\*)*)\s+(\w+)\s*;'
    for match in re.finditer(var_decl, harness):
        if match.group(2) not in var_types:
            var_types[match.group(2)] = match.group(1)

    # Look for struct variable declarations
    struct_decl = r'(\w+)\s+(\w+)\s*;'
    for match in re.finditer(struct_decl, harness):
        if match.group(2) not in var_types:
            var_types[match.group(2)] = match.group(1)

    return var_types

def analyze_question(question_dir):
    """Analyze a single question and report signature issues."""
    evaluate_path = os.path.join(question_dir, 'evaluate.py')
    input_path = os.path.join(question_dir, 'input.txt')

    if not os.path.exists(evaluate_path) or not os.path.exists(input_path):
        return None

    with open(evaluate_path, 'r') as f:
        eval_content = f.read()

    with open(input_path, 'r') as f:
        input_content = f.read()

    result = extract_harness_signatures(eval_content)
    if not result:
        return None

    prototypes, structs, harness = result

    # Extract signatures from input.txt
    input_sigs = {}
    sig_pattern = r'^\s*((?:const\s+)?(?:struct\s+)?\w+(?:\s*\*)*)\s+(\w+)\s*\(([^)]*)\)\s*;'
    for line in input_content.split('\n'):
        match = re.match(sig_pattern, line.strip())
        if match:
            ret_type = match.group(1).strip()
            func_name = match.group(2).strip()
            params = match.group(3).strip()
            input_sigs[func_name] = (ret_type, params)

    # Compare
    issues = []
    for func_name, (harness_ret, harness_params) in prototypes.items():
        if func_name in input_sigs:
            input_ret, input_params = input_sigs[func_name]
            # Normalize for comparison
            h_ret = harness_ret.replace(' ', '')
            i_ret = input_ret.replace(' ', '')
            h_params = harness_params.replace(' ', '')
            i_params = input_params.replace(' ', '')

            if h_ret != i_ret or h_params != i_params:
                issues.append({
                    'func': func_name,
                    'harness': f"{harness_ret} {func_name}({harness_params})",
                    'input': f"{input_ret} {func_name}({input_params})"
                })

    return {
        'path': question_dir,
        'issues': issues,
        'harness_funcs': prototypes,
        'input_funcs': input_sigs
    }

def main():
    # Find all basic_implementation questions
    questions = glob.glob(os.path.join(BASE_DIR, "*/basic_implementation/question_*/"))

    total_issues = 0
    questions_with_issues = []

    for q in sorted(questions):
        result = analyze_question(q)
        if result and result['issues']:
            questions_with_issues.append(result)
            total_issues += len(result['issues'])
            rel_path = q.replace(BASE_DIR + '/', '')
            print(f"\n{rel_path}:")
            for issue in result['issues']:
                print(f"  {issue['func']}:")
                print(f"    HARNESS: {issue['harness']}")
                print(f"    INPUT:   {issue['input']}")

    print(f"\n{'='*70}")
    print(f"Total questions with signature issues: {len(questions_with_issues)}")
    print(f"Total function signature mismatches: {total_issues}")

    return questions_with_issues

if __name__ == '__main__':
    main()
