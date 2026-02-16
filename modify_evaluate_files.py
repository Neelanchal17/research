#!/usr/bin/env python3
"""
Script to add performance testing to all evaluate.py files in RAID questions.
"""

import os
import re
import sys

BASE_PATH = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/raid"

CATEGORIES = ["performance_optimizations", "new_feature_development"]

HELPER_FUNCTIONS = '''

def get_reference_code():
    """Load reference code from ref_answer.py"""
    ref_answer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer', 'ref_answer.py')
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", ref_answer_path)
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output: str) -> float:
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\\s*([\\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')

'''

NEW_EVALUATE_FUNCTION = '''def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', code)

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if compile_result.returncode != 0:
            return (False, None, compile_result.stderr)
    except subprocess.TimeoutExpired:
        return (False, None, "Compilation timed out")

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', student_output)
        if not score_match:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
        if ref_time > 0 and student_time < float('inf'):
            ratio = student_time / ref_time
            if ratio <= 1.5:
                perf_score = 1.0
            elif ratio <= 2.0:
                perf_score = 0.75
            elif ratio <= 3.0:
                perf_score = 0.5
            else:
                perf_score = 0.0
        else:
            perf_score = 0.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf')
        }

        _passed = final_score >= 0.5

        return (_passed, _result, final_score, None)

'''


def get_main_functions_from_harness(harness_code):
    """Extract the function calls from main() to determine what to benchmark."""
    # Find the main function
    main_match = re.search(r'int main\(\)\s*\{(.*?)\n\s*printf\("Score:', harness_code, re.DOTALL)
    if not main_match:
        return None

    main_body = main_match.group(1)

    # Find function calls that look like the main operations being tested
    # Look for function calls that aren't standard library functions
    func_calls = re.findall(r'\b(\w+_\w+)\s*\(', main_body)

    # Filter out common standard library functions
    stdlib_funcs = {'memset', 'memcpy', 'memcmp', 'printf', 'setup_valid_array', 'setup_array',
                    'compute_expected_parity', 'verify_stripe'}

    main_funcs = [f for f in func_calls if f not in stdlib_funcs]
    return list(set(main_funcs))


def generate_perf_test_code(harness_code, question_dir):
    """Generate performance test code based on the test harness."""
    # Find what variables and functions are used
    main_funcs = get_main_functions_from_harness(harness_code)

    if not main_funcs:
        return None

    # Try to extract key variables and structures from main
    main_match = re.search(r'int main\(\)\s*\{(.*?)printf\("Score:', harness_code, re.DOTALL)
    if not main_match:
        return None

    main_body = main_match.group(1)

    # Find variable declarations
    struct_decls = re.findall(r'(struct\s+\w+)\s+(\w+)', main_body)

    # Build the performance test based on the question
    perf_code = """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
"""

    # Add struct re-initializations
    for struct_type, var_name in struct_decls[:2]:  # Limit to first 2 structs
        perf_code += f"        {struct_type} perf_{var_name};\n"

    # Call init function if found
    init_funcs = [f for f in main_funcs if 'init' in f.lower()]
    if init_funcs and struct_decls:
        init_func = init_funcs[0]
        var_name = struct_decls[0][1]
        perf_code += f"        {init_func}(&perf_{var_name}"

        # Check if init needs additional args
        init_pattern = rf'{init_func}\s*\([^)]+\)'
        init_call_match = re.search(init_pattern, main_body)
        if init_call_match:
            call_str = init_call_match.group(0)
            # Count commas to see if there are extra args
            comma_count = call_str.count(',')
            if comma_count == 1:
                # Try to find the second argument
                arg_match = re.search(rf'{init_func}\s*\(\s*&?\w+\s*,\s*(\d+)', main_body)
                if arg_match:
                    perf_code += f", {arg_match.group(1)}"
        perf_code += ");\n"

    # Call main operation functions in a loop
    op_funcs = [f for f in main_funcs if 'init' not in f.lower() and 'get' not in f.lower() and 'efficiency' not in f.lower() and 'ratio' not in f.lower() and 'variance' not in f.lower() and 'rate' not in f.lower()]

    if op_funcs and struct_decls:
        var_name = struct_decls[0][1]
        perf_code += "        for (int inner = 0; inner < 100; inner++) {\n"
        for func in op_funcs[:2]:  # Limit to first 2 operation functions
            # Try to find the original call pattern
            func_pattern = rf'{func}\s*\([^;]+\);'
            func_match = re.search(func_pattern, main_body)
            if func_match:
                # Modify the call to use perf_ prefix for variables
                original_call = func_match.group(0)
                modified_call = original_call
                for _, vn in struct_decls:
                    modified_call = re.sub(rf'&{vn}\b', f'&perf_{vn}', modified_call)
                    modified_call = re.sub(rf'\b{vn}\b(?!\w)', f'perf_{vn}', modified_call)
                perf_code += f"            {modified_call}\n"
                break  # Only use first matching function
        perf_code += "        }\n"

    perf_code += """    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
"""

    return perf_code


def process_evaluate_file(filepath):
    """Process a single evaluate.py file to add performance testing."""
    print(f"Processing: {filepath}")

    with open(filepath, 'r') as f:
        content = f.read()

    # Check if already modified
    if 'get_reference_code' in content and 'PERF_TIME' in content:
        print(f"  Already modified, skipping")
        return True

    # Find the TEST_HARNESS
    harness_match = re.search(r"TEST_HARNESS\s*=\s*'''(.+?)'''", content, re.DOTALL)
    if not harness_match:
        print(f"  Could not find TEST_HARNESS, skipping")
        return False

    harness_code = harness_match.group(1)

    # 1. Add time.h to includes if not present
    if '#include <time.h>' not in harness_code:
        # Find the last #include line
        last_include = re.search(r'(#include\s*<[^>]+>\s*\n)(?!#include)', harness_code)
        if last_include:
            insert_pos = last_include.end()
            harness_code = harness_code[:insert_pos] + '#include <time.h>\n' + harness_code[insert_pos:]

    # 2. Generate and add performance test code before return
    perf_code = generate_perf_test_code(harness_code, os.path.dirname(filepath))

    if perf_code:
        # Find the return statement in main
        return_pattern = r'(\n\s*)(return\s+[^;]+;\s*\n\})'
        return_match = re.search(return_pattern, harness_code)
        if return_match:
            harness_code = harness_code[:return_match.start()] + '\n' + perf_code + '\n' + return_match.group(1) + return_match.group(2) + harness_code[return_match.end():]

    # Replace the TEST_HARNESS in content
    content = re.sub(r"TEST_HARNESS\s*=\s*'''(.+?)'''", f"TEST_HARNESS = '''{harness_code}'''", content, flags=re.DOTALL)

    # 3. Add helper functions after imports
    import_section_end = re.search(r'(import tempfile\n)', content)
    if import_section_end:
        insert_pos = import_section_end.end()
        content = content[:insert_pos] + HELPER_FUNCTIONS + content[insert_pos:]

    # 4. Replace the evaluate_llm_response function
    eval_func_pattern = r'def evaluate_llm_response\(response: Response_structure\) -> tuple:.*?(?=\n\nif __name__|$)'
    content = re.sub(eval_func_pattern, NEW_EVALUATE_FUNCTION, content, flags=re.DOTALL)

    # Write the modified content
    with open(filepath, 'w') as f:
        f.write(content)

    print(f"  Modified successfully")
    return True


def main():
    for category in CATEGORIES:
        category_path = os.path.join(BASE_PATH, category)
        if not os.path.exists(category_path):
            print(f"Category path not found: {category_path}")
            continue

        for q_num in range(1, 13):
            question_dir = f"question_{q_num:02d}"
            eval_path = os.path.join(category_path, question_dir, "evaluate.py")

            if os.path.exists(eval_path):
                process_evaluate_file(eval_path)
            else:
                print(f"Not found: {eval_path}")


if __name__ == "__main__":
    main()
