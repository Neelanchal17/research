#!/usr/bin/env python3
"""
Reference answer for: Flash State Tracking Answer Derivation:
- The -F flag shows flash states after each command
- Pages transition through states: Invalid (i) -> Erased (E) -> Valid (v)
- Log-structured writes fill pages sequentially within blocks
- Overwrites create new pages; old pages become stale (still 'v' but not live)
- The Live row shows '+' for pages referenced by current FTL mapping
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running `python ssd.py -T log -s 2 -n 10 -C -F` shows both commands and flash states after each operation. Initially, all pages are in 'i' (invalid) state. When the first write occurs, the SSD erases block 0 (making pages 0-9 show 'E' for erased), then programs page 0 (changing it to 'v' for valid). Subsequent writes fill pages sequentially: page 1, 2, 3, etc. The FTL table updates to map each logical address to its physical location. If a logical address is rewritten, a new physical page is allocated (the old one becomes stale/dead but still shows 'v'). The Live row shows '+' for pages that are currently valid and referenced by the FTL. By predicting the state before using -F, you can verify understanding of how log-structured SSDs allocate pages sequentially and track liveness through the FTL mapping."""


if __name__ == "__main__":
    print(get_reference_answer())
