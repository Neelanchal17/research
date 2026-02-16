#!/usr/bin/env python3
"""
Reference answer for: Log-Structured SSD Operation Analysis Answer Derivation:
- Running ssd.py with -T log uses log-structured SSD mode
- The -s 1 flag sets random seed to 1 for reproducible workload
- The -n 10 flag generates 10 random commands
- The -C flag shows the actual commands executed
- Log-structured SSD writes sequentially to physical pages, maintaining FTL mapping
- Different seeds produce different workloads for exploration
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running `python ssd.py -T log -s 1 -n 10 -C` shows the operations that take place. With seed 1 and 10 commands, the simulator generates a mix of read, write, and trim operations on the log-structured SSD. The -C flag reveals each command such as writes to various logical pages (e.g., write(71, x), write(36, q), etc.) and reads from previously written pages. The log-structured approach writes data sequentially to physical pages 0, 1, 2, etc. in the first block, while maintaining the FTL mapping from logical to physical addresses. Different seeds (-s 2, -s 3, etc.) produce different random workloads with varying patterns of reads, writes, and trims, allowing exploration of how the log-structured SSD handles diverse access patterns."""


if __name__ == "__main__":
    print(get_reference_answer())
