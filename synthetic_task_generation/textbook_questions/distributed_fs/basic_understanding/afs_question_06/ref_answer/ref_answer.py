#!/usr/bin/env python3
"""
Reference answer for: AFS Write-Write Conflicts Answer Derivation: When two clients write to the same file, the final value depends on which client closes last (last writer wins semantics)
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Workload -A oa1:w1:c1,oa1:w1:c1 means:
- Client 0: open 'a', write to it (value becomes 1), close
- Client 1: open 'a', write to it (value becomes 2), close Initial file value: 0
Client 0's write sets value to 1
Client 1's write sets value to 2 **Schedule -S 011100:**
Order: c0-open, c1-open, c1-write, c1-close, c0-write, c0-close
- c1 closes first, flushes 2 to server
- c0 closes last, flushes 1 to server
- **Final value: 1** (client 0's write wins, it closed last) **Schedule -S 010011:**
Order: c0-open, c1-open, c0-write, c0-close, c1-write, c1-close
- c0 closes first, flushes 1 to server
- c1 closes last, flushes 2 to server
- **Final value: 2** (client 1's write wins, it closed last) **What determines the final value?**
The final value is determined by which client closes LAST. In AFS with "last writer wins" semantics, the client that flushes its changes to the server last overwrites any previous values. This is a form of write-write conflict where the last close wins, regardless of when the writes actually occurred."""


if __name__ == "__main__":
    print(get_reference_answer())
