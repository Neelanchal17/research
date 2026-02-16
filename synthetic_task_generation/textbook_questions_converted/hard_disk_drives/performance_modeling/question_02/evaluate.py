import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for seek time calculations with different seek speeds.

    Block 30 is on track 2 (inner track).
    Starting position: track 0.
    Tracks to move: 2

    Seek time formula: (tracks * track_width) / seek_speed = (2 * 40) / S = 80 / S

    Correct answers:
    - Part A: S=1 -> 80/1 = 80 time units
    - Part B: S=2 -> 80/2 = 40 time units
    - Part C: S=4 -> 80/4 = 20 time units
    - Part D: S=0.1 -> 80/0.1 = 800 time units
    """
    score = 0.0
    total_parts = 4

    # Part A: Seek time with -S 1 should be 80
    if response.part_a_seek_time_S1 == 80:
        score += 1.0

    # Part B: Seek time with -S 2 should be 40
    if response.part_b_seek_time_S2 == 40:
        score += 1.0

    # Part C: Seek time with -S 4 should be 20
    if response.part_c_seek_time_S4 == 20:
        score += 1.0

    # Part D: Seek time with -S 0.1 should be 800
    if response.part_d_seek_time_S01 == 800:
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_seek_time_S1=80,
        part_b_seek_time_S2=40,
        part_c_seek_time_S4=20,
        part_d_seek_time_S01=800
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
