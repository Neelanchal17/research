#!/usr/bin/env python3
"""
Reference answer for: Log-Structured vs Direct SSD Comparison Answer Derivation:
- Direct approach: erases entire block before every write
- Must read valid pages, erase block, rewrite all + new data
- Log-structured: writes sequentially, only erases when moving to new block
- Log-structured typically 10-100x faster for write-heavy workloads
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """The direct approach performs dramatically worse than log-structured. Running `python ssd.py -T direct -s 1 -n 10 -S` vs `python ssd.py -T log -s 1 -n 10 -S` shows: Direct approach issues:
- Every write triggers a block erase (1000us each)
- Must read all valid pages in block before erasing
- Must rewrite all valid pages plus new data after erasing
- Results in many more erases, reads, and writes Log-structured approach:
- Only erases when entering a new block (once per ~10 pages)
- Writes are simple appends (40us each)
- No extra reads needed for writes Performance comparison: Log-structured can be 10-100x faster than direct for write-heavy workloads. For example, 10 writes with direct might require 10 erases (10,000us) plus extra reads/writes, while log-structured needs only 1 erase (1000us) plus 10 programs (400us). The difference becomes even more pronounced with more writes or when blocks have more valid pages to preserve."""


if __name__ == "__main__":
    print(get_reference_answer())
