#!/usr/bin/env python3
"""
Reference answer for: Workload Skew Effects on SSD Answer Derivation:
- -K 80/20 sends 80% of writes to 20% of addresses (hot data)
- Hot blocks have more dead pages, potentially helping GC efficiency
- -k 100 creates uniform data first, then applies skew
- Mixed hot/cold data is worst case for GC (must copy cold pages)
- Demonstrates need for hot/cold data separation
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Workload skew significantly impacts SSD performance, especially garbage collection: With -K 80/20 (80% of writes to 20% of addresses):
- Using `-T direct -n 1000 -K 80/20 -S`: Shows that 20% of logical addresses receive most writes
- Hot blocks (frequently rewritten) have higher erase counts
- Direct approach suffers extreme wear on hot blocks With log-structured `-T log -n 1000 -K 80/20 -S`:
- Hot data creates dead pages more quickly
- GC finds blocks with more dead pages (good for efficiency)
- Write amplification may actually decrease with skew because hot blocks have fewer live pages to copy
- However, wear concentration on certain blocks can reduce SSD lifespan Using -k 100 with skew (`-T log -n 1000 -K 80/20 -k 100`):
- First 100 writes create uniform cold data
- Subsequent writes update only 20% of addresses (hot data)
- GC now faces mixed blocks: hot data near cold data
- This is the worst case for GC: must copy cold (live) pages repeatedly
- Each GC of a hot block must relocate the cold pages mixed in
- Results in higher write amplification than pure hot data This demonstrates why real SSDs use techniques like hot/cold data separation to improve GC efficiency and reduce wear."""


if __name__ == "__main__":
    print(get_reference_answer())
