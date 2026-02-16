#!/usr/bin/env python3
"""
Reference answer for: AFS Workload Analysis with Random Scheduling Answer Derivation: Workload: c0 opens, writes, closes file 'a'; c1 opens, reads, closes file 'a' The value c1 reads depends on whether c1's open happens before or after c0's close
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """The workload -A oa1:w1:c1,oa1:r1:c1 means:
- Client 0: open 'a', write to it (value becomes 1), close
- Client 1: open 'a', read from it, close Client 1 can read either 0 or 1, depending on the interleaving: **Client 1 reads 0** when: Client 1 opens the file BEFORE client 0 closes (and flushes) its write. **Client 1 reads 1** when: Client 1 opens the file AFTER client 0 closes (and flushes) its write. Counting interleavings (6 operations total, 3 per client):
- Total possible interleavings: C(6,3) = 20 Analysis:
- Interleavings where c1 opens before c0 closes: 10 schedules -> reads 0
- Interleavings where c1 opens after c0 closes: 10 schedules -> reads 1 So the answer is: Client 1 reads 0 in 10 interleavings, and reads 1 in 10 interleavings. The key insight is that the value client 1 reads depends entirely on whether it opens the file before or after client 0's close operation flushes the new value to the server."""


if __name__ == "__main__":
    print(get_reference_answer())
