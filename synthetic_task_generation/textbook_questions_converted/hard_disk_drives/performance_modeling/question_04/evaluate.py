import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for FIFO vs SSTF scheduling comparison.

    Request sequence: blocks 7, 30, 8
    Starting position: track 0, angle 0

    With FIFO (7 -> 30 -> 8):
    - Block 7: Seek=0, Rotate=15, Transfer=30, Total=45
    - Block 30: Seek=80, Rotate=220, Transfer=30, Total=330
    - Block 8: Seek=80, Rotate=310, Transfer=30, Total=420
    - Total: 45 + 330 + 420 = 795

    With SSTF (7 -> 8 -> 30):
    - Block 7: Seek=0, Rotate=15, Transfer=30, Total=45
    - Block 8: Seek=0, Rotate=0, Transfer=30, Total=30 (sequential after block 7)
    - Block 30: Seek=80, Rotate=190, Transfer=30, Total=300
    - Total: 45 + 30 + 300 = 375

    Time saved: 795 - 375 = 420

    Correct answers:
    - Part A: 795 time units (FIFO)
    - Part B: 375 time units (SSTF)
    - Part C: 420 time units saved
    """
    score = 0.0
    total_parts = 3

    # Part A: FIFO total time should be 795
    if abs(response.part_a_fifo_total_time - 795) <= 10:  # Allow small tolerance
        score += 1.0

    # Part B: SSTF total time should be 375
    if abs(response.part_b_sstf_total_time - 375) <= 10:  # Allow small tolerance
        score += 1.0

    # Part C: Time saved should be 420
    if abs(response.part_c_time_saved - 420) <= 20:  # Allow small tolerance
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_fifo_total_time=795,
        part_b_sstf_total_time=375,
        part_c_time_saved=420
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
