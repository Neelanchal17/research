#!/usr/bin/env python3
"""
Reference answer for: FFS Contiguous Allocation Policy Answer Derivation: -C n requires n contiguous free blocks before allocating. With -C 2, file /i skips single-block gaps and allocates contiguously. This improves sequential read but may slightly increase span metrics.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """The -C flag controls contiguous allocation in FFS. **Without -C (default -C 1):**
- File /i fills gaps: interleaved pattern `ibidifihi iii`
- Filespan: 21, Dirspan: 22
- Poor sequential read due to fragmentation **With -C 2:**
- File /i skips single-block gaps, allocates contiguously: `-b-d-f-hi iiiiiii`
- Filespan: 25, Dirspan: 26
- Excellent sequential read performance (8 contiguous blocks) **How layout changes as -C increases:**
- -C 1: Any free block used
- -C 2: Need 2+ contiguous free blocks
- -C 3+: Need even larger contiguous regions
- Small gaps preserved, files more contiguous **Impact on filespan and dirspan:**
Surprisingly, span metrics slightly INCREASE with -C because:
1. File starts at higher address (after gaps)
2. But blocks are contiguous (better performance) **Tradeoffs:**
- Sequential read: BETTER (contiguous blocks)
- Span metrics: Slightly worse (higher starting address)
- Space utilization: Gaps may go unused
- Best for: Large files, sequential workloads **Key insight:**
-C trades span metrics for actual sequential performance. Contiguous blocks matter
more for real disk performance than the absolute span distance."""


if __name__ == "__main__":
    print(get_reference_answer())
