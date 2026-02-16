#!/usr/bin/env python3
"""
Reference answer for: SSD Performance Calculation Answer Derivation:
- Performance = (Erases * erase_time) + (Programs * program_time) + (Reads * read_time)
- Default times: erase=1000us, program=40us, read=10us
- Log-structured SSD only erases when entering a new block
- The -S flag shows operation counts and calculated times
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """To estimate workload time, count operations and multiply by their times. Running `python ssd.py -T log -s 1 -n 10 -S` shows the statistics. For a log-structured SSD with seed 1 and 10 commands:
- First write requires 1 erase (1000 us) plus the page program (40 us)
- Each additional write costs 40 us (no erase needed until block fills)
- Each read costs 10 us Total time = (Erases * 1000) + (Programs * 40) + (Reads * 10) microseconds The -S output shows exact counts: number of erases, programs (writes), and reads performed. With default times (erase=1000, program=40, read=10), you can verify your estimate matches the "Total time" shown. For example, if there's 1 erase, 6 writes, and 4 reads: 1*1000 + 6*40 + 4*10 = 1000 + 240 + 40 = 1280 microseconds. The -E, -W, -R flags allow exploring how different timing parameters affect overall performance."""


if __name__ == "__main__":
    print(get_reference_answer())
