def evaluate_performance_model(response: str,
                                tolerance_pct: float = 2.0) -> dict:
    parsed = extract_answer(response)
    expected = [4.4, 1.59, 2.4, 1.46, 1.0,1.0]

    if parsed is None:
        return {"score": 0.0, "error": "No numerical answer found"}

    ## Calculate tolerance
    tolerance = expected * (tolerance_pct / 100.0)

    if abs(parsed - expected) <= tolerance:
        return {
            "score": 1.0,
            "parsed": parsed,
            "expected": expected,
            "within_tolerance": True
        }

    return {
        "score": 0.0,
        "parsed": parsed,
        "expected": expected,
        "within_tolerance": False
    }

