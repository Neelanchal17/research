#!/usr/bin/env python3
"""
Transform evaluate.py files to add performance testing.
"""

import os
import re
import sys
import subprocess

BASE_PATH = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/raid"

def add_helper_functions(content):
    """Add helper functions after imports."""
    helper_code = '''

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
    # Find end of imports section (after 'import tempfile')
    import_match = re.search(r'(import tempfile\n)', content)
    if import_match:
        insert_pos = import_match.end()
        return content[:insert_pos] + helper_code + content[insert_pos:]
    return content


def add_time_header(harness_code):
    """Add time.h to includes if not present."""
    if '#include <time.h>' in harness_code:
        return harness_code

    # Find the last #include line and add time.h after it
    lines = harness_code.split('\n')
    result = []
    last_include_idx = -1

    for i, line in enumerate(lines):
        if line.strip().startswith('#include'):
            last_include_idx = i

    for i, line in enumerate(lines):
        result.append(line)
        if i == last_include_idx:
            result.append('#include <time.h>')

    return '\n'.join(result)


def extract_perf_test_info(harness_code):
    """Extract information needed to build performance test."""
    # Find the main struct type and variable
    struct_match = re.search(r'struct\s+(\w+)\s+(\w+)\s*;', harness_code)
    if not struct_match:
        # Try typedef structs
        struct_match = re.search(r'(\w+)\s+(\w+)\s*;.*?/\*.*?Student', harness_code, re.DOTALL)

    if struct_match:
        struct_type = struct_match.group(1)
        if 'struct' not in struct_type:
            struct_type = struct_match.group(1)
        var_name = struct_match.group(2)
    else:
        struct_type = None
        var_name = None

    # Find init function
    init_func = None
    init_match = re.search(r'\b(\w+_init)\s*\(&(\w+)', harness_code)
    if init_match:
        init_func = init_match.group(1)
        var_name = init_match.group(2)

    # Find main operation function (not init, not get_*)
    op_func = None
    func_calls = re.findall(r'\b(\w+)\s*\(&?' + (var_name if var_name else r'\w+') + r'\b', harness_code)
    for func in func_calls:
        if func and 'init' not in func.lower() and not func.startswith('get_') and func not in ['memset', 'memcpy', 'memcmp', 'printf', 'abs', 'srand', 'rand', 'setup_valid_array', 'setup_array', 'compute_expected_parity', 'verify_stripe', 'baseline_movement']:
            op_func = func
            break

    return struct_type, var_name, init_func, op_func


def generate_perf_test(harness_code):
    """Generate performance test code based on the harness."""
    struct_type, var_name, init_func, op_func = extract_perf_test_info(harness_code)

    if not init_func or not var_name:
        # Fallback: try to find struct declaration in main
        main_match = re.search(r'int main\(\)\s*\{(.+?)printf\("Score:', harness_code, re.DOTALL)
        if main_match:
            main_body = main_match.group(1)
            # Find struct declaration
            struct_decl = re.search(r'(struct\s+\w+)\s+(\w+)\s*;', main_body)
            if struct_decl:
                struct_type = struct_decl.group(1)
                var_name = struct_decl.group(2)
            else:
                # Try typedef style
                typedef_decl = re.search(r'(\w+Mirror|\w+Stats|\w+Tracker|\w+Result|\w+Status)\s+(\w+)\s*;', main_body)
                if typedef_decl:
                    struct_type = typedef_decl.group(1)
                    var_name = typedef_decl.group(2)

            # Find init function call
            init_call = re.search(r'(\w+_init)\s*\(&(\w+)', main_body)
            if init_call:
                init_func = init_call.group(1)
                var_name = init_call.group(2)

    if not init_func or not var_name:
        return None

    # Get full struct type
    struct_decl = re.search(rf'(struct\s+\w+)\s+{var_name}\s*;', harness_code)
    if struct_decl:
        struct_type = struct_decl.group(1)

    # Find what the init function takes as additional args
    init_args = ""
    init_call_match = re.search(rf'{init_func}\s*\(&{var_name}([^)]*)\)', harness_code)
    if init_call_match:
        extra_args = init_call_match.group(1)
        if extra_args.strip():
            init_args = extra_args

    # Find main operation in a loop
    op_call = None
    # Look for function calls inside loops in main
    loop_body_match = re.search(r'for\s*\([^)]+\)\s*\{([^}]+)\}', harness_code)
    if loop_body_match:
        loop_body = loop_body_match.group(1)
        func_call_match = re.search(r'(\w+)\s*\(&?' + var_name + r'[^;]+;', loop_body)
        if func_call_match:
            op_call = func_call_match.group(0)
            op_func = func_call_match.group(1)

    if not op_call:
        # Try to construct a simple call
        if op_func:
            op_call = f'{op_func}(&perf_{var_name}, 0);'
        else:
            return None

    # Modify the operation call to use perf_ prefix
    perf_op_call = re.sub(rf'\b{var_name}\b', f'perf_{var_name}', op_call)

    perf_code = f'''
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {{
        {struct_type} perf_{var_name};
        {init_func}(&perf_{var_name}{init_args});
        for (int perf_inner = 0; perf_inner < 100; perf_inner++) {{
            {perf_op_call}
        }}
    }}
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
'''
    return perf_code


def add_perf_test_to_harness(harness_code):
    """Add performance test code to the harness before return."""
    perf_test = generate_perf_test(harness_code)

    if not perf_test:
        return harness_code

    # Find the printf("Score:...) line and insert before return
    score_match = re.search(r'(printf\("Score:[^"]+", passed\);)\s*\n(\s*return\s+)', harness_code)
    if score_match:
        insert_pos = score_match.end(1)
        return harness_code[:insert_pos] + '\n' + perf_test + '\n' + harness_code[score_match.start(2):]

    return harness_code


def get_new_evaluate_function():
    """Return the new evaluate_llm_response function."""
    return '''def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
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


def replace_evaluate_function(content):
    """Replace the evaluate_llm_response function."""
    new_func = get_new_evaluate_function()

    # Find and replace the old evaluate_llm_response function
    # Pattern to match from 'def evaluate_llm_response' to next function or end
    pattern = r'def evaluate_llm_response\(response: Response_structure\) -> tuple:.*?(?=\nif __name__|$)'

    match = re.search(pattern, content, flags=re.DOTALL)
    if match:
        content = content[:match.start()] + new_func + content[match.end():]

    return content


def process_file(filepath):
    """Process a single evaluate.py file."""
    print(f"Processing: {filepath}")

    with open(filepath, 'r') as f:
        content = f.read()

    # Check if already processed
    if 'get_reference_code' in content and 'PERF_TIME' in content:
        print(f"  Already modified, skipping")
        return True

    # Extract TEST_HARNESS
    harness_match = re.search(r"TEST_HARNESS = '''(.+?)'''", content, re.DOTALL)
    if not harness_match:
        print(f"  ERROR: Could not find TEST_HARNESS")
        return False

    harness_code = harness_match.group(1)

    # Step 1: Add time.h to harness
    harness_code = add_time_header(harness_code)

    # Step 2: Add performance test to harness
    harness_code = add_perf_test_to_harness(harness_code)

    # Replace harness in content
    content = re.sub(r"TEST_HARNESS = '''(.+?)'''", f"TEST_HARNESS = '''{harness_code}'''", content, flags=re.DOTALL)

    # Step 3: Add helper functions after imports
    content = add_helper_functions(content)

    # Step 4: Replace evaluate_llm_response function
    content = replace_evaluate_function(content)

    # Write back
    with open(filepath, 'w') as f:
        f.write(content)

    print(f"  Modified successfully")
    return True


def test_file(filepath):
    """Test that the modified file works with the reference answer."""
    print(f"Testing: {filepath}")

    question_dir = os.path.dirname(filepath)

    test_code = f'''
import sys
sys.path.insert(0, "{question_dir}")
from evaluate import evaluate_llm_response, get_reference_code
from output_structure import Response_structure

ref_code = get_reference_code()
response = Response_structure(code=ref_code)
result = evaluate_llm_response(response)
print(f"Score: {{result[2]}}")
print(f"Passed: {{result[0]}}")
if result[1].get('time_ratio'):
    print(f"Time ratio: {{result[1]['time_ratio']:.2f}}")
'''

    try:
        result = subprocess.run(
            ['python3', '-c', test_code],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=question_dir
        )
        if result.returncode == 0:
            print(f"  Test output: {result.stdout.strip()}")
            return True
        else:
            print(f"  Test FAILED: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print(f"  Test TIMEOUT")
        return False
    except Exception as e:
        print(f"  Test ERROR: {e}")
        return False


def main():
    categories = ["performance_optimizations", "new_feature_development"]

    for category in categories:
        category_path = os.path.join(BASE_PATH, category)
        print(f"\n=== Processing {category} ===\n")

        for q_num in range(1, 13):
            question_dir = f"question_{q_num:02d}"
            eval_path = os.path.join(category_path, question_dir, "evaluate.py")

            if os.path.exists(eval_path):
                success = process_file(eval_path)
                if success:
                    test_file(eval_path)
            else:
                print(f"Not found: {eval_path}")


if __name__ == "__main__":
    main()
