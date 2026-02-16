#!/usr/bin/env python3
"""
Reference answer for: AFS Predicting Server Callbacks Answer Derivation: Callbacks in AFS occur when: 1. A client closes a modified file 2. Other clients have that file cached 3. Those clients need to be notified to invalidate their caches
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """A callback occurs when ALL of the following conditions are met: 1. A client (say client A) closes a file that it has modified (i.e., the file is dirty in A's cache) 2. Another client (say client B) has that same file in its cache (B fetched it previously) 3. The server has a callback promise registered for client B for that file The precise condition: When a client flushes a modified file to the server (on close), the server scans its callback list and sends invalidation callbacks to ALL other clients that have that file cached. Key observations:
- Callbacks happen at close time, not at write time (this is AFS's "close-to-open" consistency)
- Only clients with the file in their cache receive callbacks
- The writing client does NOT receive a callback for its own write
- Multiple clients can receive callbacks for a single file update
- If a client opens a file after another has modified and closed it, no callback is needed (the client fetches the fresh version)"""


if __name__ == "__main__":
    print(get_reference_answer())
