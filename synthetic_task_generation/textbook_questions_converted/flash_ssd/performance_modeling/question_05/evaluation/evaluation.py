#!/usr/bin/env python3
"""
Evaluation script for: Log-Structured vs Direct-Mapped SSD Performance Comparison

Configuration: 8 blocks, 8 pages per block

Part A: Direct-mapped block erases for 32 random rewrites
- Each rewrite to a previously-written page requires erasing its block
- 32 rewrites = 32 block erases
- Answer: 32

Part B: Log-structured physical writes
- Initial 64 writes: 64 physical writes
- 32 rewrites: 32 physical writes
- GC: 2 cycles * 2 blocks * 4 live pages = 16 GC copies
- Total = 64 + 32 + 16 = 112 physical writes

Part C: Write Amplification
- Physical writes = 112
- Logical writes = 96 (64 + 32)
- WA = 112 / 96 = 1.166... ≈ 1.17

Part D: C is correct
- Log-structured has lower WA for overwrites because:
  - It doesn't erase-before-write like direct-mapped
  - GC overhead (WA ~1.17) is much less than direct-mapped overhead
  - Direct-mapped must read+erase+write 8 pages for each 1-page update
"""

def evaluate(response: dict) -> dict:
    expected_a = 32
    expected_b = 112
    expected_c = 1.17
    expected_d = "C"

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.get('part_a')
    if part_a == expected_a:
        score += 0.25
        feedback.append("Part A: Correct - 32 block erases for direct-mapped")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b
    part_b = response.get('part_b')
    if part_b == expected_b:
        score += 0.25
        feedback.append("Part B: Correct - 112 total physical writes (64+32+16)")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c (allow tolerance for rounding)
    part_c = response.get('part_c')
    if part_c is not None and abs(part_c - expected_c) < 0.02:
        score += 0.25
        feedback.append(f"Part C: Correct - WA ≈ {expected_c}")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    # Check part_d
    part_d = response.get('part_d', '').upper().strip()
    if part_d == expected_d:
        score += 0.25
        feedback.append("Part D: Correct - Log-structured has lower WA for overwrites")
    else:
        feedback.append(f"Part D: Incorrect - expected {expected_d}, got {part_d}")

    return {
        "score": round(score, 4),
        "feedback": "; ".join(feedback)
    }


if __name__ == "__main__":
    test_response = {"part_a": 32, "part_b": 112, "part_c": 1.17, "part_d": "C"}
    result = evaluate(test_response)
    print(f"Test result: {result}")
