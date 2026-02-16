#!/usr/bin/env python3
"""
Reference answer for: Read Failures in SSD Simulation Answer Derivation:
- The -r flag sets the percentage of reads that may target uninitialized addresses
- -r 20 means 20% of reads can target any address (including unwritten ones)
- Reads to uninitialized addresses return "fail: uninitialized read"
- Without -r, simulator ensures reads only target previously written addresses
- This simulates realistic error scenarios
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """The -r 20 flag sets read_fail to 20, meaning 20% of read operations may attempt to read from uninitialized addresses. Running `python ssd.py -T log -s 1 -n 10 -r 20 -C` shows that some read commands now return "fail: uninitialized read" instead of successfully returning data. Without the -r flag, the simulator ensures reads only target addresses that have been previously written. With -r 20, 20% of reads can target any address, including ones that haven't been written yet, causing read failures. This simulates more realistic scenarios where a system might attempt to read data that doesn't exist, testing error handling and the SSD's response to invalid read requests. The difference is visible in the output where some reads succeed and return data while others fail."""


if __name__ == "__main__":
    print(get_reference_answer())
