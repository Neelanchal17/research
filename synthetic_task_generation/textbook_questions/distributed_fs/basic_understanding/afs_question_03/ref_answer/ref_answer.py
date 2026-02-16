#!/usr/bin/env python3
"""
Reference answer for: AFS Predicting Cache State Answer Derivation: Cache state in AFS includes: data, valid, dirty, refcnt Each operation (open, read, write, close, callback) modifies these fields
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """To predict cache state, track these transitions: 1. On OPEN (for read): - If file not in cache or invalid: fetch from server, set v=1, d=0, r=1 - If file in cache and valid: increment r (refcnt) 2. On OPEN (for write): - Same as read, but d will become 1 after write 3. On READ: - No state change (just returns cached value) 4. On WRITE: - Update cached value, set d=1 (dirty) 5. On CLOSE: - Decrement r (refcnt) - If d=1 (dirty), flush to server, then set d=0, v=1 - If r becomes 0 and v=0, remove from cache 6. On CALLBACK (invalidation from server): - Set v=0 (invalid) - Note: file stays in cache if r > 0 (still open) Example trace:
- c0 open:a -> cache: [a:0 (v=1,d=0,r=1)]
- c0 write:1 -> cache: [a:1 (v=1,d=1,r=1)]
- c0 close -> flush to server, cache: [a:1 (v=1,d=0,r=0)]
- If c1 had file cached, c1's cache becomes: [a:? (v=0,...)]"""


if __name__ == "__main__":
    print(get_reference_answer())
