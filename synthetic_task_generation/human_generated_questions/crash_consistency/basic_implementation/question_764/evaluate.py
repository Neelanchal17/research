def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    expected_outputs = [10, -1, 30, 40, -1]
    return {"score": result / 5}