#!/usr/bin/env python3
"""
Reference answer for: Garbage Collection Overhead Analysis Answer Derivation:
- -J flag shows GC internal operations: reads, writes, erases
- GC creates write amplification (more physical writes than logical)
- Ideal SSD has no erases and no GC overhead
- Direct approach is worst: erases on every write
- Log-structured is middle ground: occasional GC overhead
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running `python ssd.py -T log -n 1000 -C -J -S` reveals GC behavior and overhead: GC Operations (shown with -J):
- "gc N:: read(physical_page=X)" - reading live pages from block being cleaned
- "gc N:: write()" - writing live pages to new location
- "gc N:: erase(block=Y)" - erasing the cleaned block GC Overhead observed:
- Extra reads: GC must read all live pages before erasing
- Extra writes: Live pages are rewritten to new locations
- Extra erases: Each GC cycle erases at least one block Comparison with ideal SSD (-T ideal):
- Ideal has 0 erases (no flash constraints simulated)
- Ideal has exactly the number of writes = logical writes
- Log-structured has more writes due to GC copying live pages
- Write amplification = physical_writes / logical_writes (typically > 1) Comparison with direct approach (-T direct):
- Direct has many more erases (one per write vs. occasional GC erases)
- Direct has many more reads (must read entire block before each write)
- Direct has many more programs (must rewrite valid pages after each erase)
- Log-structured is superior in all metrics: fewer erases, reads, and programs The log-structured approach's GC overhead is significant but still far less than direct's per-write overhead."""


if __name__ == "__main__":
    print(get_reference_answer())
