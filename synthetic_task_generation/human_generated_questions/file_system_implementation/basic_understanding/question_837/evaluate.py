def evaluate(response: str) -> dict:
    expected = 4402345721856
    parsed = extract_number(response)
    # Allow ±0.1% tolerance for rounding
    correct = abs(parsed - expected) / expected < 0.001 if parsed else False
    return {"score": 1.0 if correct else 0.0, "expected": expected, "parsed": parsed}