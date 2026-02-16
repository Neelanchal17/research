#!/usr/bin/env python3
"""
Reference answer for: AFS Specific Schedule Analysis Answer Derivation: Analyze each schedule to determine when c1's open happens relative to c0's close c1 reads 0 if open before close, reads 1 if open after close
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Workload: Client 0 does open-write-close, Client 1 does open-read-close on file 'a'.
File 'a' starts with value 0; Client 0's write changes it to 1. **Schedule -S 01 (alternating):**
Order: c0-open, c1-open, c0-write, c1-read, c0-close, c1-close
- c1 opens before c0 closes, so c1 gets value 0 from server
- c1 reads: **0** **Schedule -S 100011:**
Order: c0-open, c0-write, c0-close, c1-open, c1-read, c1-close
- c0 completes entirely first, flushes value 1 to server
- c1 opens after c0 closes, fetches value 1
- c1 reads: **1** **Schedule -S 011100:**
Order: c0-open, c1-open, c1-read, c1-close, c0-write, c0-close
- c1 opens and reads before c0 even writes
- c1 reads: **0** Key insight: Client 1 reads 1 only if its open operation happens AFTER client 0's close operation (which flushes the written value to the server). Otherwise, client 1 reads the old value 0."""


if __name__ == "__main__":
    print(get_reference_answer())
