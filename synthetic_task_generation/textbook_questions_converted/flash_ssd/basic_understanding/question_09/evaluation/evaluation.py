#!/usr/bin/env python3
"""
Evaluation script for: Workload Skew Effects on SSD Performance

Calculations:
Part A: Writes to hot addresses = 80% * 500 = 400 writes

Part B: Average writes per hot address = 400 / 20 = 20.0 writes

Part C: Skewed workload (B) typically has LOWER write amplification because:
        - Hot blocks have many stale pages (few live pages to copy during GC)
        - In uniform workload, all blocks have similar staleness ratios
        - When GC cleans a hot block in skewed workload, most pages are stale
        Answer: B

Part D: True - Separating hot and cold data means:
        - Hot blocks can be GC'd with minimal live page copies
        - Cold blocks rarely need GC
        - Avoids copying cold data just because it's mixed with hot stale data
"""

def evaluate(response: dict) -> dict:
    expected_a = 400   # 80% of 500
    expected_b = 20.0  # 400 / 20
    expected_c = "B"
    expected_d = True

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.get('part_a')
    if part_a == expected_a:
        score += 0.25
        feedback.append("Part A: Correct - 400 writes to hot addresses (80% of 500)")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b (allow small floating point tolerance)
    part_b = response.get('part_b')
    if part_b is not None and abs(part_b - expected_b) < 0.01:
        score += 0.25
        feedback.append("Part B: Correct - 20.0 writes per hot address (400/20)")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c
    part_c = response.get('part_c', '').upper().strip()
    if part_c == expected_c:
        score += 0.25
        feedback.append("Part C: Correct - Skewed workload has lower WA (hot blocks have more stale pages)")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    # Check part_d
    part_d = response.get('part_d')
    if part_d == expected_d:
        score += 0.25
        feedback.append("Part D: Correct - hot/cold separation reduces write amplification")
    else:
        feedback.append(f"Part D: Incorrect - expected {expected_d}, got {part_d}")

    return {
        "score": round(score, 4),
        "feedback": "; ".join(feedback)
    }


if __name__ == "__main__":
    test_response = {"part_a": 400, "part_b": 20.0, "part_c": "B", "part_d": True}
    result = evaluate(test_response)
    print(f"Test result: {result}")
