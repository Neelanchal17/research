TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;
    void *disks[4] = {(void*)0, (void*)1, (void*)2, (void*)3};
    raid5_t r = {.num_disks = 4, .num_stripes = 1, .disks = disks};

    /* Initialize test data */
    memset(disk_data[0], 0xAA, CHUNK_SIZE);
    memset(disk_data[1], 0xBB, CHUNK_SIZE);
    memset(disk_data[2], 0xCC, CHUNK_SIZE);
    memset(disk_data[3], 0xDD, CHUNK_SIZE);

    printf("Test 1: Successful rebuild when all reads succeed... ");
    {
        read_fail_disk = -1;
        read_count = 0;
        write_count = 0;
        int ret = raid5_rebuild(&r, 0);
        if (ret == 0 && write_count > 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ret=%d, writes=%d)\\n", ret, write_count);
        }
    }

    printf("Test 2: Returns error when disk read fails... ");
    {
        read_fail_disk = 1;  /* Disk 1 will fail reads */
        read_count = 0;
        write_count = 0;
        int ret = raid5_rebuild(&r, 0);  /* Rebuild disk 0 */
        if (ret != 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (should return error on read failure)\\n");
        }
    }

    printf("Test 3: Reads from all non-failed disks... ");
    {
        read_fail_disk = -1;
        read_count = 0;
        int ret = raid5_rebuild(&r, 0);
        /* Should read from disks 1, 2, 3 (3 reads per stripe) */
        if (ret == 0 && read_count == 3) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (read_count=%d, expected 3)\\n", read_count);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "A"

def extract_c_code(response: str) -> str:
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    return response

def check_mcq_answer(response: str) -> bool:
    response_upper = response.upper()
    if re.search(r'\b' + MCQ_ANSWER + r'\b', response_upper):
        return True
    return False

def evaluate_llm_response(response: Response_structure):
    response_str = f"{response.answer}\n{response.code}"
    results = {"mcq_correct": False, "code_score": 0.0}

    results["mcq_correct"] = check_mcq_answer(response_str)

    student_code = extract_c_code(response_str)
    if not student_code.strip():
        _score = 0.5 if results["mcq_correct"] else 0.0
        _passed = _score >= 0.5
        return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}, _score, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                code_passed = int(score_match.group(1))
                code_total = int(score_match.group(2))
                code_score = code_passed / code_total
                final_score = (0.5 if results["mcq_correct"] else 0.0) + (0.5 * code_score)
                _passed = final_score >= 0.5
                return (_passed, {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": code_passed, "code_total": code_total, "compiled": True, "output": output}, final_score, None)
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}, _score, None)
        except Exception as e:
            _score = 0.5 if results["mcq_correct"] else 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": _score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}, _score, None)

