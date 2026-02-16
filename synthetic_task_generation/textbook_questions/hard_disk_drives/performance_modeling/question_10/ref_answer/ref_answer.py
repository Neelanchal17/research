#!/usr/bin/env python3
"""
Reference answer for: Greedy vs Optimal Answer Derivation: Greedy algorithms make locally optimal choices but may miss globally optimal solutions. Key scenarios where greedy fails: 1. Missing sequential read opportunities 2. Not batching same-track requests 3. Suboptimal when future requests are predictable
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Example where greedy is not optimal: -a 7,15,8 (blocks 7,8 adjacent on outer track, block 15 on middle) Greedy (SATF) might pick: 7 -> 15 -> 8
(if 15 is better positioned after servicing 7) Optimal: 7 -> 8 (sequential read!) -> 15
(batching same-track requests is better overall) Why greedy fails:
1. Misses sequential read opportunities
2. Doesn't batch same-track requests
3. Local optimization != global optimization Why greedy is still used:
1. Finding optimal is NP-hard (exponential)
2. Greedy is fast (O(n) or O(n^2))
3. "Good enough" for most practical cases
4. Dynamic request patterns make optimal impractical Better heuristics:
- SCAN/C-SCAN considers track ordering
- Elevator algorithm balances fairness and efficiency"""


if __name__ == "__main__":
    print(get_reference_answer())
