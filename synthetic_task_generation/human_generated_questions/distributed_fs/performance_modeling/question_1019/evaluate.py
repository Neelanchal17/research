def evaluate(response: str) -> dict:
    import re
    expected = 22.025
    numbers = re.findall(r"(\d+(?:\.\d+)?)", response)
    if numbers:
        parsed = float(numbers[-1])
        if parsed == expected:
            return {"score": 1.0}
    return {"score": 0.0}