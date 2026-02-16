def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if "18" in line_answer:
        score += 0.3
    elif "19" in line_answer and "23" in line_answer:
        score += 0.3

    # Try to compile (20%)
    compile_result = compile_c_code(fixed_code, test_harness)
    if compile_result.success:
        score += 0.2

        # Run tests (50%)
        run_result = run_tests(compile_result.executable)
        score += 0.5 * (run_result.passed / run_result.total)

    return {"score": score, "compiled": compile_result.success,
            "tests_passed": run_result.passed if compile_result.success else 0}