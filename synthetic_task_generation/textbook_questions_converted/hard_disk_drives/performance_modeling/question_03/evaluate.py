import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for rotation and transfer time calculations with different rotation speeds.

    Block 0 requires 165 degrees of rotation from starting position.
    Block spans 30 degrees.

    Rotation time = degrees_to_rotate / rotation_speed
    Transfer time = block_degrees / rotation_speed = 30 / R

    Correct answers:
    - Part A: R=1 -> 165/1 = 165 time units
    - Part B: R=1 -> 30/1 = 30 time units
    - Part C: R=0.5 -> 165/0.5 = 330 time units
    - Part D: R=0.5 -> 30/0.5 = 60 time units
    - Part E: R=0.1 -> 165/0.1 = 1650 time units
    - Part F: R=0.1 -> 30/0.1 = 300 time units
    """
    score = 0.0
    total_parts = 6

    # Part A: Rotation time with -R 1 should be 165
    if response.part_a_rotation_time_R1 == 165:
        score += 1.0

    # Part B: Transfer time with -R 1 should be 30
    if response.part_b_transfer_time_R1 == 30:
        score += 1.0

    # Part C: Rotation time with -R 0.5 should be 330
    if response.part_c_rotation_time_R05 == 330:
        score += 1.0

    # Part D: Transfer time with -R 0.5 should be 60
    if response.part_d_transfer_time_R05 == 60:
        score += 1.0

    # Part E: Rotation time with -R 0.1 should be 1650
    if response.part_e_rotation_time_R01 == 1650:
        score += 1.0

    # Part F: Transfer time with -R 0.1 should be 300
    if response.part_f_transfer_time_R01 == 300:
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_rotation_time_R1=165,
        part_b_transfer_time_R1=30,
        part_c_rotation_time_R05=330,
        part_d_transfer_time_R05=60,
        part_e_rotation_time_R01=1650,
        part_f_transfer_time_R01=300
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
