#!/usr/bin/env python3
"""
Reference answer for: AFS Predicting Client Read Values Answer Derivation: In AFS, predicting read values requires understanding: 1. Initial file values (files a=0, b=1, etc.) 2. Caching: clients cache files on open 3. Callbacks: server notifies clients when cached files change 4. Close-to-open consistency: changes visible after close
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """To predict read values in AFS, you need to understand the caching and callback mechanism: 1. Initial file values: Files start with values 0, 1, 2, etc. (file 'a' = 0, 'b' = 1, etc.) 2. Reading behavior: When a client reads a file: - If the file is not cached or cache is invalid, fetch from server - Return the cached value 3. Writing behavior: When a client writes to a file: - The cached value is updated locally - On close, the new value is flushed to the server - Server triggers callbacks to invalidate other clients' caches 4. Tracing example with -s 0 -C 2 -n 1: - Client 0 opens file, reads/writes, closes (value changes) - Client 1 opens same file, gets updated value if c0 closed first - Final values depend on interleaving of operations The key insight is that the value a client reads depends on:
- Whether the file is in the client's cache and valid
- Whether another client has modified and closed the file (triggering callbacks)
- The order in which open/read/write/close operations are scheduled"""


if __name__ == "__main__":
    print(get_reference_answer())
