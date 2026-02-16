def evaluate(response: str) -> dict:
    expected = {"A", "B", "C"}
    parsed = extract_letters(response)
    if parsed == expected:
        return {"score": 1.0}
    # Partial credit: Jaccard similarity
    intersection = len(parsed & expected)
    union = len(parsed | expected)
    return {"score": intersection / union if union > 0 else 0.0}