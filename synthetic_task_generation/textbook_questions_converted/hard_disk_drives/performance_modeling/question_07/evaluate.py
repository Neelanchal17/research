import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for zone bit recording calculations.

    With -z 10,20,30:
    - Outer track: 360/10 = 36 blocks, each spanning 10 degrees
    - Middle track: 360/20 = 18 blocks, each spanning 20 degrees
    - Inner track: 360/30 = 12 blocks, each spanning 30 degrees

    Transfer time = angular_size / rotation_speed (with rotation_speed = 1)
    Bandwidth = 1 / transfer_time

    Correct answers:
    - Part A: 36 blocks on outer track (360/10)
    - Part B: 12 blocks on inner track (360/30)
    - Part C: 10 time units (10 degrees at 1 degree/time unit)
    - Part D: 30 time units (30 degrees at 1 degree/time unit)
    - Part E: 3.0 (outer bandwidth = 1/10, inner bandwidth = 1/30, ratio = 3)
    """
    score = 0.0
    total_parts = 5

    # Part A: Outer track blocks should be 36
    if response.part_a_outer_blocks == 36:
        score += 1.0

    # Part B: Inner track blocks should be 12
    if response.part_b_inner_blocks == 12:
        score += 1.0

    # Part C: Outer transfer time should be 10
    if response.part_c_outer_transfer_time == 10:
        score += 1.0

    # Part D: Inner transfer time should be 30
    if response.part_d_inner_transfer_time == 30:
        score += 1.0

    # Part E: Bandwidth ratio should be 3.0
    if abs(response.part_e_bandwidth_ratio - 3.0) < 0.1:
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_outer_blocks=36,
        part_b_inner_blocks=12,
        part_c_outer_transfer_time=10,
        part_d_inner_transfer_time=30,
        part_e_bandwidth_ratio=3.0
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
