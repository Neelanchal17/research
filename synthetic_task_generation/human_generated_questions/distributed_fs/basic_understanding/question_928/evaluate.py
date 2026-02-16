def evaluate(response: str) -> dict:
    expected = "B"
    parsed = extract_letter(response)
    return {"score": 1.0 if parsed == expected else 0.0}