import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for track skew calculations.

    Track skew formula: skew = ceil(seek_time_per_track / degrees_per_block)
    seek_time = track_width / seek_speed = 40 / S
    degrees_per_block = 30

    Correct answers:
    - Part A: seek_time = 40 / 1 = 40 time units
    - Part B: rotation = 40 degrees (at 1 degree per time unit)
    - Part C: skew = ceil(40 / 30) = ceil(1.33) = 2 blocks
    - Part D: seek_time = 40 / 2 = 20, skew = ceil(20 / 30) = ceil(0.67) = 1 block
    - Part E: seek_time = 40 / 4 = 10, skew = ceil(10 / 30) = ceil(0.33) = 1 block
    """
    score = 0.0
    total_parts = 5

    # Part A: Seek time should be 40
    if response.part_a_seek_time == 40:
        score += 1.0

    # Part B: Rotation during seek should be 40 degrees
    if response.part_b_rotation_degrees == 40:
        score += 1.0

    # Part C: Optimal skew with -S 1 should be 2
    if response.part_c_optimal_skew_S1 == 2:
        score += 1.0

    # Part D: Optimal skew with -S 2 should be 1
    if response.part_d_optimal_skew_S2 == 1:
        score += 1.0

    # Part E: Optimal skew with -S 4 should be 1
    if response.part_e_optimal_skew_S4 == 1:
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_seek_time=40,
        part_b_rotation_degrees=40,
        part_c_optimal_skew_S1=2,
        part_d_optimal_skew_S2=1,
        part_e_optimal_skew_S4=1
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
