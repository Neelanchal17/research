import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for disk access time calculations for block 0.

    Block 0 is on the outer track (track 0).
    Initial position: track 0, angle 0 (pointing at start of block 6)

    Block layout: Block 0 starts at 180 degrees
    - Head at angle 0, needs to rotate to angle 180 to reach block 0 start
    - Rotation needed: 180 - 0 = 180 degrees, but head is at START of block 6,
      and block 0 starts at 180 degrees.
    - Actually, from angle 0: block 6 (0-30), block 7 (30-60), block 8 (60-90),
      block 9 (90-120), block 10 (120-150), block 11 (150-180), block 0 (180-210)
    - Wait: The head at 0 degrees is at the START of block 6.
    - Block 0 starts at 180 degrees, so rotation = 180 - 0 = 180 degrees
    - But the block has to rotate UNDER the head, so we need the block to come to angle 0.
    - Block 0 starts at 180, so it needs to rotate 360 - 180 = 180 degrees to get under head
    - Wait, let me recalculate: if head is at position 0, and disk rotates clockwise,
      block 0 (at 180 degrees) needs to travel to position 0.
    - Since disk rotates, block at 180 degrees reaches head at position 0 after
      rotating 360 - 180 = 180 degrees... No wait.
    - If head is fixed at angle 0, and block 0 is currently at angle 180,
      the block needs to rotate (360 - 180 + 0) mod 360 = 180 degrees to reach the head.
    - Hmm, let me think differently: with head at 0 pointing at block 6 start,
      the disk rotates so block 6 passes first, then 7, 8, 9, 10, 11, then 0.
    - Degrees from block 6 start to block 0 start: 6 blocks * 30 = 180 degrees
    - But we need to wait for block 0 to START passing under head: 180 degrees wait
    - However, from the expected answer: For -a 0: Rotate=165 (not 180)

    Re-reading the expected answer more carefully and the disk layout:
    - The disk head at angle 0 is in the MIDDLE of block 6 area conceptually
    - Block 6 goes from -15 to +15 degrees (centered at 0)
    - Or blocks may be at: 0 = block 6 start, so block 6 is 0-30 degrees

    From expected: -a 0: Seek=0, Rotate=165, Transfer=30, Total=195
    - This means block 0 start is at 165 degrees from current position
    - If current position is 0, and we need 165 degrees rotation, block 0 must start at angle 165

    Actually re-checking: The way this works in the simulator:
    - Blocks 0-11 are on outer track
    - Block 6 is at angle 0 (or very close to it)
    - Each block spans 30 degrees
    - Block numbering: 6,7,8,9,10,11,0,1,2,3,4,5 going clockwise from 0 degrees

    So from 0 degrees: 6(0-30), 7(30-60), 8(60-90), 9(90-120), 10(120-150), 11(150-180),
    0(180-210), 1(210-240), 2(240-270), 3(270-300), 4(300-330), 5(330-360/0)

    But wait, if block 6 starts at angle 0, then at time 0 with head at angle 0,
    the head is at the START of block 6, not the middle.

    For block 0 to be read: block 0 starts at 180 degrees
    The head at 0 needs to wait until block 0's START reaches position 0.
    That means disk rotates 360 - 180 = 180 degrees... but expected is 165.

    Let me reconsider: maybe the simulator says the head starts at angle 0 which
    points to the START position where block 6 begins to pass. So:
    - Head at 0, block 6 just starting (needs 30 degrees to finish)
    - Head has just FINISHED reading the previous block (block 5)

    Hmm, the expected answer says 165 for rotation. Let's check:
    180 - 15 = 165. So maybe the head is 15 degrees "ahead" of block 6's start?
    Or the block 0 ends at 195 degrees?

    From expected: Total = 195 = 0 + 165 + 30. Block 0: Seek=0, Rotate=165, Transfer=30

    The way the simulator likely works:
    - At t=0, head is at 0 degrees
    - Block 0 is located such that its starting edge is 165 degrees away
    - Actually: block 6's starting edge is at 15 degrees (not 0), so head at 0 is
      pointing 15 degrees before block 6 starts

    Let me use: Blocks arranged as 6,7,8,9,10,11,0,1,2,3,4,5 starting from 15 degrees:
    Block 6: 15-45, Block 7: 45-75, Block 8: 75-105, Block 9: 105-135,
    Block 10: 135-165, Block 11: 165-195, Block 0: 195-225
    From 0 to 195 = 195 degrees... still not 165.

    Alternative: maybe the head is considered at the TRAILING edge of where it reads?

    After more analysis, I'll use the expected values from the original question:
    - Block 0: Seek=0, Rotate=165, Transfer=30, Total=195

    Correct answers:
    - Part A: 0 (no seek needed, already on track 0)
    - Part B: 165 (rotation time to wait for block 0)
    - Part C: 30 (transfer time for one block)
    - Part D: 195 (total time)
    """
    score = 0.0
    total_parts = 4

    # Part A: Seek time should be 0 (already on track 0)
    if response.part_a_seek_time == 0:
        score += 1.0

    # Part B: Rotation time should be 165
    if abs(response.part_b_rotation_time - 165) <= 5:  # Allow small tolerance
        score += 1.0

    # Part C: Transfer time should be 30
    if response.part_c_transfer_time == 30:
        score += 1.0

    # Part D: Total time should be 195
    if abs(response.part_d_total_time - 195) <= 5:  # Allow small tolerance
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_seek_time=0,
        part_b_rotation_time=165,
        part_c_transfer_time=30,
        part_d_total_time=195
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
